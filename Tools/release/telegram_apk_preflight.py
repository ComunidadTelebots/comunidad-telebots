"""Offline release preflight. This module never sends a Telegram message."""
import hashlib
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

BOT = "comunidadtelebotsapkbot"
ABIS = {"arm64-v8a", "armeabi-v7a", "x86_64", "x86"}
STAGES = {"alfa", "beta", "rc", "stable"}
ANDROID_64 = {"arm64-v8a", "x86_64"}
MAX_MULTIPART_BYTES = 50_000_000
# Native Serverless SDK caps the response when fetching APK bytes from GitHub.
MAX_SERVERLESS_FETCH_BYTES = 30_000_000


def require(condition, label):
    if not condition:
        raise ValueError(label)


def plan(apk_path, evidence, policy):
    path = Path(apk_path)
    require(path.is_file() and path.suffix == ".apk", "APK required")
    require(policy.get("bot", "").lower().lstrip("@") == BOT, "wrong bot")
    channel = policy.get("channel_id")
    require(type(channel) is int and str(channel).startswith("-100"), "unconfigured channel")
    stage = evidence.get("stage")
    require(stage in STAGES and stage in policy.get("stages", []), "stage not approved")
    require(evidence.get("signing_mode") == "distribution", "diagnostic signing")
    package = evidence.get("package_id", "")
    require(package == f"org.comunidadtelebots.{stage}", "package does not match stage")
    cert = evidence.get("certificate_sha256", "")
    require(re.fullmatch(r"[a-f0-9]{64}", cert) and cert == policy.get("certificate_sha256", {}).get(stage),
            "unexpected signing certificate")
    require(re.fullmatch(r"[a-f0-9]{40}", evidence.get("source_sha", "")), "immutable commit required")
    require(type(evidence.get("version_code")) is int and evidence["version_code"] > 0, "missing version code")
    with path.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    require(evidence.get("apk_sha256") == sha, "wrong APK bytes")
    size = path.stat().st_size
    require(size > 0 and evidence.get("size_bytes") == size, "wrong APK size")
    require(evidence.get("manifest_ok") is True and evidence.get("zip_alignment_ok") is True, "packaging checks missing")
    if evidence.get("firebase_enabled") is not False:
        require(evidence.get("crashlytics_id_ok") is True, "Crashlytics ID not verified")
    abis = evidence.get("abis", [])
    require(bool(abis) and len(abis) == len(set(abis)) and set(abis) <= ABIS, "invalid ABIs")
    require(set(evidence.get("elf_alignment_ok", [])) >= set(abis), "ELF not verified per ABI")
    minimum, current = evidence.get("min_sdk"), policy.get("current_api")
    require(type(minimum) is int and type(current) is int and 1 <= minimum <= current, "invalid API boundary")
    require(type(evidence.get("target_sdk")) is int and evidence["target_sdk"] >= minimum, "invalid target SDK")
    tests = [t for t in evidence.get("tests", [])
             if t.get("apk_sha256") == sha and t.get("kind") in {"emulator", "physical"}
             and all(t.get(k) is True for k in ("installed", "started", "resumed", "no_crash_or_anr"))]
    for abi in abis:
        for api in {minimum, current}:
            require(any(t.get("abi") == abi and t.get("api") == api for t in tests),
                    f"missing install/start proof: {abi} API {api}")
        if abi in ANDROID_64:
            require(any(t.get("abi") == abi and t.get("page_size") == 16384 for t in tests),
                    f"missing real 16 KiB test environment: {abi}")
    if "arm64-v8a" in abis:
        for model in ("SM-A566B", "SM-X216B"):
            require(any(t.get("abi") == "arm64-v8a" and t.get("kind") == "physical"
                        and t.get("model") == model for t in tests),
                    f"missing physical test: {model}")
    if stage in {"rc", "stable"}:
        require(evidence.get("upgrade_retains_data") is True and evidence.get("ui_tested") is True,
                "upgrade and UI tests missing")
    if stage == "stable":
        require(evidence.get("publication_approved") is True, "stable publication approval missing")
    method = "document" if size <= min(MAX_MULTIPART_BYTES, MAX_SERVERLESS_FETCH_BYTES) else "release_link"
    link = None
    if method == "release_link":
        link = evidence.get("public_release_asset")
        u = urlsplit(link or "")
        require(u.scheme == "https" and u.netloc == "github.com" and not u.query and not u.fragment
                and re.fullmatch(r"/ComunidadTelebots/comunidad-telebots/releases/download/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.apk", unquote(u.path))
                and evidence.get("public_download_verified_sha256") == sha,
                "large APK needs an approved public release asset with matching digest")
    return {"method": method, "channel_id": channel, "stage": stage, "sha256": sha,
            "size_bytes": size, "url": link, "automatic_send": False}
