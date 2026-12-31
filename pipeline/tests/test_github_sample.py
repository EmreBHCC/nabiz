from pipeline.github_sample import dependencies, project, summarize


def repo():
    return dict(id="A", primaryLanguage={"name": "Python"},
                languages=dict(totalSize=100, edges=[dict(size=n, node=dict(name=k))
                                                    for n, k in [(91, "Python"), (5, "Go"), (4, "CSS")]]),
                f0=dict(text='{"dependencies":{"react":"*", "react-dom":"*","openai":"*"},"devDependencies":{"vite":"*"}}'),
                f1=dict(text="OpenAI>=1\n# torch\nhuggingface_hub[cli]"),
                f2=dict(text='[project]\ndependencies=["fastapi"]'))


def test_distinct_repositories_and_packages():
    r = repo()
    data = summarize([r, r, dict(r, id="B", isPrivate=True), dict(r, id="C", isFork=True),
                      dict(r, id="D", isArchived=True)])
    assert data["count"] == 1
    assert data["primary"] == [{"name": "Python", "count": 1}]
    assert {row["name"] for row in data["languages"]} == {"Go", "Python"}
    assert data["tech"] == [{"name": x, "count": 1} for x in ["FastAPI", "React"]]
    assert data["ai"] == [{"name": x, "count": 1} for x in ["Hugging Face Hub", "OpenAI SDK"]]


def test_other_ecosystems():
    assert dependencies("go.mod", "require (\n gorm.io/gorm v1.2\n abc v1 // indirect\n)")[1] == ["gorm.io/gorm"]
    assert "tokio" in dependencies("Cargo.toml", '[dependencies]\ntokio="1"')[1]
    assert "laravel/framework" in dependencies("composer.json", '{"require":{"laravel/framework":"*"}}')[1]
    assert dependencies("pom.xml", "<project><dependencies><dependency><groupId>a</groupId><artifactId>b</artifactId></dependency></dependencies></project>")[1] == ["a:b"]


def test_unsupported_files():
    assert project(dict(repo(), f0={"text":"{}"}, f1={"text":"torch","isTruncated":True}, f2={"text":"["})) is None
