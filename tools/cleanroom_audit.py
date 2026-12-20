"""Clean-room repository compliance audit for ff7fs-android."""
import os
import sys

FORBIDDEN_EXTS = {".pak", ".ushaderbytecode", ".luac", ".uasset", ".umap", ".npbk"}
SKIP_DIRS = {".git", "__pycache__", "userdata", "build", ".gradle"}


def audit_repo(root: str) -> list[str]:
    violations = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            ext = os.path.splitext(fname)[1].lower()
            if ext in FORBIDDEN_EXTS:
                violations.append(os.path.relpath(os.path.join(dirpath, fname), root))
    return violations


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    issues = audit_repo(target)
    if issues:
        print("FAIL: Forbidden proprietary asset files found:", issues)
        sys.exit(1)
    print("PASS: Clean-room repository audit succeeded (0 forbidden assets).")
