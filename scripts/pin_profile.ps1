$ErrorActionPreference = 'Stop'

$repo = 'Vignesh1231234/Vignesh1231234'
$raw = gh api "repos/$repo/contents/README.md" -H 'Accept: application/vnd.github.raw+json' | Out-String
$sha = (gh api "repos/$repo/contents/README.md" --jq '.sha').Trim()

$section = @'

## 📌 Pinned · DRAVEN

<p align="center">
  <a href="https://github.com/Vignesh1231234/DRAVEN">
    <img src="https://raw.githubusercontent.com/Vignesh1231234/DRAVEN/main/docs/assets/banner.svg" alt="DRAVEN — Beyond Intelligence" width="100%">
  </a>
</p>

<div align="center">

[![DRAVEN](https://img.shields.io/badge/DRAVEN-Beyond%20Intelligence-7c4dff?style=for-the-badge)](https://github.com/Vignesh1231234/DRAVEN)
![Inference](https://img.shields.io/badge/inference-llama.cpp%20%7C%20Ollama-2ea043?style=for-the-badge)
![Tests](https://img.shields.io/badge/tests-13%20passing-2ea043?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-7c4dff?style=for-the-badge)

**A local-first, autonomous AI platform.** Real GGUF inference, 11 intelligence divisions, sandboxed tools, encrypted memory and a cinematic Three.js command center. No subscriptions, no artificial token limits.

[**Open DRAVEN**](https://github.com/Vignesh1231234/DRAVEN) · [Animated README](https://github.com/Vignesh1231234/DRAVEN#readme)

<img src="https://raw.githubusercontent.com/Vignesh1231234/DRAVEN/main/docs/assets/neural-core.svg" alt="DRAVEN runtime state machine" width="100%">

</div>

'@

if ($raw.Contains('## 📌 Pinned · DRAVEN')) {
    Write-Host 'DRAVEN is already pinned in the profile README.'
    return
}

$anchor = "![Git](https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=white)`r`n`r`n<div align=`"center`">"
if (-not $raw.Contains($anchor)) {
    # Fall back to LF-only anchor.
    $anchor = "![Git](https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=white)`n`n<div align=`"center`">"
}
if (-not $raw.Contains($anchor)) { throw 'Anchor not found in profile README' }

$replacement = "![Git](https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=white)`r`n`r`n" + $section.Trim() + "`r`n`r`n<div align=`"center`">"
$updated = $raw.Replace($anchor, $replacement)

$bytes = [Text.Encoding]::UTF8.GetBytes($updated)
$b64 = [Convert]::ToBase64String($bytes)

gh api -X PUT "repos/$repo/contents/README.md" `
    -f message='Pin DRAVEN to profile' `
    -f content=$b64 `
    -f sha=$sha | Select-Object -First 1

Write-Host 'Profile README updated.'
