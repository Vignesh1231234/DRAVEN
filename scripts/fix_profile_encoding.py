"""Fix mojibake introduced by PowerShell 5.1 ANSI script parsing."""
import base64
import subprocess

REPO = "Vignesh1231234/Vignesh1231234"

def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, check=True).stdout

raw = gh("api", f"repos/{REPO}/contents/README.md", "-H", "Accept: application/vnd.github.raw+json")
text = raw.decode("utf-8")
sha = gh("api", f"repos/{REPO}/contents/README.md", "--jq", ".sha").decode().strip()

fixes = {
    "ðŸ“Œ": "📌",
    "Â·": "·",
    "â€“": "–",
    "â€”": "—",
    "â€™": "'",
}
for bad, good in fixes.items():
    text = text.replace(bad, good)

if not any(bad in raw.decode("utf-8") for bad in fixes):
    print("No mojibake found; nothing to fix.")
else:
    payload = base64.b64encode(text.encode("utf-8")).decode()
    gh(
        "api", "-X", "PUT", f"repos/{REPO}/contents/README.md",
        "-f", "message=Fix profile README encoding",
        "-f", f"content={payload}",
        "-f", f"sha={sha}",
    )
    print("Encoding fixed.")
