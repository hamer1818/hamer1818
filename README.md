<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/hamer1818/hamer1818/output/header-dark-sm.svg">
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/hamer1818/hamer1818/output/header-light-sm.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/hamer1818/hamer1818/output/header-dark.svg">
  <img src="https://raw.githubusercontent.com/hamer1818/hamer1818/output/header-light.svg" alt="Terminal: TulparLang compiles about.tpr; running it prints Hamza Ortatepe, backend and systems developer, creator of TulparLang" width="100%">
</picture>

Based in Türkiye. I like native, dependency-free software: small binaries, fast startup, nothing extra to install. Most of what I build is backend services, language tooling and Linux utilities that sit close to the system.

[hamza.tr](https://hamza.tr) · [LinkedIn](https://linkedin.com/in/hamzaortatepe) · [info@hamza.tr](mailto:info@hamza.tr)

---

### TulparLang

[![Stars](https://img.shields.io/github/stars/hamer1818/TulparLang?style=flat-square)](https://github.com/hamer1818/TulparLang/stargazers) [![Release](https://img.shields.io/github/v/release/hamer1818/TulparLang?style=flat-square)](https://github.com/hamer1818/TulparLang/releases/latest) [![Build](https://img.shields.io/github/actions/workflow/status/hamer1818/TulparLang/build.yml?style=flat-square&label=build)](https://github.com/hamer1818/TulparLang/actions/workflows/build.yml) [![License](https://img.shields.io/github/license/hamer1818/TulparLang?style=flat-square)](https://github.com/hamer1818/TulparLang/blob/main/LICENSE)

A statically typed language with Python-like syntax that compiles `.tpr` files ahead of time into native binaries. An HTTP/HTTPS server, JSON, SQLite and an ORM are built into the runtime, and the whole toolchain (compiler, package manager, formatter, language server) is a single ~7 MB executable. Keywords work in both Turkish and English.

```go
import "wings";

func home(req) {
    return {"hello": "world"};
}

get("/", home);
serve(8080);
```

<details>
<summary><b>How a <code>.tpr</code> file becomes a native binary</b></summary>
<br>

```mermaid
flowchart LR
    src([".tpr source"]) --> parse["Lexer & parser"]
    parse --> check["Type checker"]
    check --> ir["LLVM IR"]
    ir --> link["clang++ link"]
    rt[("Runtime<br>wings HTTP · JSON · SQLite · ORM · OpenSSL")] --> link
    link --> bin(["Native binary<br>no VM, no runtime to install"])
```

</details>

[Website](https://tulparlang.dev) · [Releases](https://github.com/hamer1818/TulparLang/releases/latest) · [VS Code extension](https://github.com/hamer1818/TulparLang-ext) · Written in Tulpar: [TulparTools](https://github.com/hamer1818/TulparTools), [tpr-yt](https://github.com/hamer1818/tpr-yt)

---

### Selected projects

| Project | What it does | Stack |
|---|---|---|
| [tulpar-engine](https://github.com/hamer1818/tulpar-engine) | Mobile-first game engine (ARM + Vulkan) with a fiber job system and TulparLang bridge | C++17 |
| [OwnCam](https://github.com/hamer1818/OwnCam) | Turns an Android phone into a Linux webcam over Wi-Fi, with GPU background removal | Rust |
| [dpi-dashboard](https://github.com/hamer1818/dpi-dashboard) | One-click DPI bypass setup with tray app and auto-updates, for Windows and Linux | Python |
| [lan-share](https://github.com/hamer1818/lan-share) | LAN file-sharing server in a single ~2 MB static exe, 6–8× faster than the Python reference | C++ |
| [pc-panel](https://github.com/hamer1818/pc-panel) | 4.3″ ESP32-S3 touch panel for PC stats, media controls and dev status | C · Python |
| [frostbite-lcd](https://github.com/hamer1818/frostbite-lcd) | Shows CPU temperature on AIO cooler LCDs under Linux | Python |

---

### Activity

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/hamer1818/hamer1818/output/stats-dark-sm.svg">
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/hamer1818/hamer1818/output/stats-light-sm.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/hamer1818/hamer1818/output/stats-dark.svg">
  <img src="https://raw.githubusercontent.com/hamer1818/hamer1818/output/stats-light.svg" alt="GitHub activity: contributions and merged pull requests in the last year, TulparLang releases and most used languages" width="100%">
</picture>

<sub>Latest releases · updated daily by a GitHub Action in this repo</sub>

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/hamer1818/hamer1818/output/releases-dark-sm.svg">
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/hamer1818/hamer1818/output/releases-light-sm.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/hamer1818/hamer1818/output/releases-dark.svg">
  <img src="https://raw.githubusercontent.com/hamer1818/hamer1818/output/releases-light.svg" alt="Latest releases across my public repositories" width="100%">
</picture>

---

### Stack

[![Stack](https://skillicons.dev/icons?i=c,cpp,rust,python,go,ts,dart,cmake,fastapi,postgres,sqlite,astro,react,tailwind,flutter,linux,docker,nginx&perline=18)](https://skillicons.dev)

### Background

- Computer Programming, Ege University — top graduate (GPA 3.86)
- Now studying Management Information Systems at Anadolu University
- Open to compiler and systems collaboration and freelance backend work
