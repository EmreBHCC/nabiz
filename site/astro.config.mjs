import { defineConfig } from "astro/config";

// GitHub Pages: https://emrebhcc.github.io/nabiz/
export default defineConfig({
  site: "https://emrebhcc.github.io",
  base: "/nabiz",
  output: "static",
  devToolbar: { enabled: false },
});
