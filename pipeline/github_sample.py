"""Public GitHub sample. Never execute repository contents or store raw manifests."""
import json
import os
import re
import time
import tomllib
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

import requests

from .net import USER_AGENT

OUT = Path(__file__).resolve().parents[1] / "data/github.json"
FILES = ["package.json", "requirements.txt", "pyproject.toml", "Cargo.toml",
         "go.mod", "composer.json", "pom.xml"]
QUERY = """
query($q:String!, $after:String) {
  search(query:$q, type:REPOSITORY, first:25, after:$after) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on Repository {
      id isPrivate isFork isArchived primaryLanguage { name }
      languages(first:20,orderBy:{field:SIZE,direction:DESC}) {
        totalSize edges { size node { name } }
      }
      %s
    } }
  }
}""" % "\n".join('f%d:object(expression:"HEAD:%s"){... on Blob{text isTruncated}}'
                  % (i, f) for i, f in enumerate(FILES))

# Explicit package identities avoid mixing similarly named libraries across ecosystems.
CATALOG = {
    "npm": "react=React react-dom=React next=Next.js vue=Vue nuxt=Nuxt svelte=Svelte @angular/core=Angular express=Express fastify=Fastify @nestjs/core=NestJS electron=Electron tailwindcss=Tailwind_CSS vite=Vite axios=Axios zod=Zod prisma=Prisma @prisma/client=Prisma typescript=TypeScript ws=ws lodash=Lodash react-native=React_Native astro=Astro hono=Hono @tanstack/react-query=TanStack_Query",
    "py": "fastapi=FastAPI flask=Flask django=Django pydantic=Pydantic numpy=NumPy pandas=pandas scipy=SciPy requests=Requests httpx=HTTPX sqlalchemy=SQLAlchemy uvicorn=Uvicorn aiohttp=aiohttp pillow=Pillow streamlit=Streamlit gradio=Gradio redis=Redis",
    "rs": "tokio=Tokio serde=Serde axum=Axum reqwest=reqwest clap=Clap tauri=Tauri rayon=Rayon",
    "go": "github.com/gin-gonic/gin=Gin google.golang.org/grpc=gRPC github.com/spf13/cobra=Cobra gorm.io/gorm=GORM github.com/gorilla/websocket=Gorilla_WebSocket github.com/prometheus/client_golang=Prometheus",
    "php": "laravel/framework=Laravel symfony/framework-bundle=Symfony",
    "java": "org.springframework.boot:spring-boot-starter-web=Spring_Boot org.springframework.boot:spring-boot-starter=Spring_Boot",
}
AI = {
    "py": "torch=PyTorch tensorflow=TensorFlow transformers=Transformers openai=OpenAI_SDK anthropic=Anthropic_SDK langchain=LangChain langchain-core=LangChain sentence-transformers=Sentence_Transformers scikit-learn=scikit-learn huggingface-hub=Hugging_Face_Hub ollama=Ollama llama-index=LlamaIndex mcp=MCP_SDK vllm=vLLM chromadb=Chroma tiktoken=tiktoken onnxruntime=ONNX_Runtime litellm=LiteLLM accelerate=Accelerate diffusers=Diffusers google-genai=Google_Gen_AI",
    "npm": "openai=OpenAI_SDK @anthropic-ai/sdk=Anthropic_SDK ai=Vercel_AI_SDK @modelcontextprotocol/sdk=MCP_SDK langchain=LangChain @langchain/core=LangChain ollama=Ollama @google/genai=Google_Gen_AI",
    "go": "github.com/openai/openai-go=OpenAI_SDK github.com/mark3labs/mcp-go=mcp-go",
    "rs": "candle-core=Candle rmcp=MCP_SDK",
}


def index(catalog):
    return {(eco, key): label.replace("_", " ") for eco, entries in catalog.items()
            for key, label in (s.split("=") for s in entries.split())}


TECH, ML = index(CATALOG), index(AI)


def dependencies(file, text):
    if file in ("package.json", "composer.json"):
        data = json.loads(text)
        return ("npm", data["dependencies"]) if file == "package.json" else ("php", data["require"])
    if file == "Cargo.toml":
        return "rs", tomllib.loads(text)["dependencies"]
    if file == "go.mod":
        names, block = [], False
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("require ("):
                block = True
            elif line.startswith(")"):
                block = False
            elif (block or line.startswith("require ")) and "// indirect" not in line:
                names.extend(re.findall(r"^(?:require\s+)?(\S+)\s+v\d", line))
        return "go", names
    if file == "pom.xml":
        import xml.etree.ElementTree as ET
        if "<!DOCTYPE" in text:
            return "java", []
        try:
            root = ET.fromstring(text)
        except ET.ParseError:
            return "java", []
        return "java", [(dep.findtext("{*}groupId") or "").strip() + ":" +
                        (dep.findtext("{*}artifactId") or "").strip()
                        for dep in root.findall("./{*}dependencies/{*}dependency")
                        if dep.findtext("{*}scope") != "test"]
    if file == "pyproject.toml":
        data = tomllib.loads(text)
        poetry = data.get("tool", {}).get("poetry", {}).get("dependencies", {})
        lines = list(data.get("project", {}).get("dependencies", [])) + list(poetry)
    else:
        lines = text.splitlines()
    return "py", [re.sub(r"[-_.]+", "-", m[1].lower()) for line in lines
                  if (m := re.match(r"^\s*([\w.-]+)(?=\s|[<>=!~;\[]|$)", line)) and m[1] != "python"]


def project(node):
    if not node or any(node.get(k) for k in ("isPrivate", "isArchived", "isFork")):
        return
    packages = set()
    for i, file in enumerate(FILES):
        blob = node.get(f"f{i}") or {}
        text = blob.get("text")
        if not text or blob.get("isTruncated") or len(text) > 256000:
            continue
        try:
            eco, deps = dependencies(file, text)
            if isinstance(deps, (dict, list)):
                packages.update((eco, dep) for dep in deps if isinstance(dep, str))
        except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
            continue
    langs = node.get("languages")
    if not packages or not node.get("primaryLanguage") or not langs or not langs["totalSize"]:
        return
    return {
        "primary": {node["primaryLanguage"]["name"]},
        "languages": {e["node"]["name"] for e in langs["edges"] if e["size"] * 20 >= langs["totalSize"]},
        "tech": {TECH[p] for p in packages if p in TECH},
        "ai": {ML[p] for p in packages if p in ML},
    }


def summarize(nodes):
    seen, projects = set(), []
    for node in nodes:
        if not node or node["id"] in seen:
            continue
        seen.add(node["id"])
        row = project(node)
        if row:
            projects.append(row)
    result = dict(scanned=len(seen), count=len(projects))
    for k in ("primary", "languages", "tech", "ai"):
        counts = Counter(name for row in projects for name in row[k])
        result[k] = [dict(name=name, count=n) for name, n in
                     sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:8]]
    return result


def sample(session, query):
    nodes, after = [], None
    for _ in range(8):
        time.sleep(1)
        resp = session.post("https://api.github.com/graphql", timeout=35,
                            json={"query": QUERY, "variables": {"q": query, "after": after}})
        resp.raise_for_status()
        body = resp.json()
        if body.get("errors"):
            raise ValueError(body["errors"][0]["message"][:120])
        page = body["data"]["search"]
        nodes.extend(page["nodes"])
        after = page["pageInfo"]["endCursor"]
        if not page["pageInfo"]["hasNextPage"]:
            break
    result = summarize(nodes)
    if result["count"] < 20:
        raise ValueError("Too few projects with readable dependencies")
    return result


def refresh():
    today = datetime.now(UTC).date()
    if OUT.exists() and json.loads(OUT.read_text(encoding="utf8"))["date"] == today.isoformat():
        return
    q = f"is:public fork:false archived:false pushed:>={today - timedelta(days=29)} stars:>=100 sort:stars-desc"
    with requests.Session() as s:
        s.headers.update({"User-Agent": USER_AGENT, "Authorization": "Bearer " + os.environ["GH_TOKEN"]})
        data = dict(date=today.isoformat(), general=sample(s, q), ai=sample(s, q + " topic:ai"))
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    tmp.replace(OUT)


if __name__ == "__main__":
    refresh()
