"""A bounded Lean checker. Only the host chooses imports and proof tactics."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import tempfile

STANDARD_AXIOMS = frozenset({"propext", "Classical.choice", "Quot.sound"})
FENCE = re.compile(r"```lean-claim[^\S\n]*\n([\s\S]*?)\n```")
WORDS = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
         "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10"}
OPERATORS = {"plus": "+", "minus": "-", "times": "*"}
MATH_PROMPT = re.compile(r"\b(prove|theorem|lemma|conjecture|equation|verify|counterexample|formaliz\w*|lean|mathlib|erdos|erdős|riemann)\b", re.I)
MODEL_INSTRUCTION = (
    "For a mathematical claim you can formalize accurately, append one fenced lean-claim block "
    "containing exactly one Lean proposition of type Prop. Include all assumptions as binders. "
    "Do not write Lean commands, tactic scripts, imports or a theorem body in that block. "
    "The runtime will check the exact proposition. Never say a claim has been verified yourself."
)


def arithmetic(message):
    first = message.strip().splitlines()[0] if message.strip() else ""
    first = first.split("?", 1)[0]
    first = re.sub(r"^(?:what is|what's|calculate|evaluate|is)\s+", "", first, flags=re.I)
    first = re.sub(r"\b[a-z]+\b", lambda m: WORDS.get(m[0], OPERATORS.get(m[0], m[0])),
                   first.casefold()).strip().rstrip(".")
    if not 1 <= len(first) <= 96 or not re.fullmatch(r"[0-9+*()= \t-]+", first):
        return None
    if not re.search(r"\d", first) or not re.search(r"[-+*=]", first) or re.search(r"\d{13}", first):
        return None
    sides = first.split("=")
    if len(sides) > 2 or any(not re.search(r"\d", part) for part in sides):
        return None
    return [part.strip() for part in sides]


class LeanVerifier:
    def __init__(self):
        configured = os.environ.get("MERLIN_LEAN_ROOT", "")
        self.root = Path(configured).resolve() if configured else None
        self.bwrap = Path(os.environ.get("MERLIN_LEAN_BWRAP", "/usr/bin/bwrap")).resolve()
        self.libraries = tuple(Path(p).resolve() for p in
                               os.environ.get("MERLIN_MATHLIB_PATH", "").split(os.pathsep) if p)
        self.mathlib = bool(self.libraries) and all(p.is_dir() for p in self.libraries) and any(
            (p / "Mathlib/Tactic/NormNum.olean").is_file() and (p / "Mathlib/Tactic/Ring.olean").is_file() for p in self.libraries)
        self.ready = False
        if self.root and (self.root / "bin/lean").is_file():
            probe = self._invoke("import Lean\n#check Nat\n", 6)
            self.ready = probe.get("returncode") == 0 and bool(probe.get("messages"))
        if self.ready and self.mathlib:
            probe = self._invoke("import Mathlib.Tactic.NormNum\nimport Mathlib.Tactic.Ring\n#check Nat\n", 10)
            self.mathlib = probe.get("returncode") == 0 and bool(probe.get("messages"))
        if not self.ready:
            self.mathlib = False

    def _invoke(self, source, timeout):
        if timeout < .1:
            return {"status": "timed_out"}
        with tempfile.TemporaryDirectory(prefix="merlin-lean-") as tmp:
            path = Path(tmp) / "Claim.lean"
            path.write_text(source, encoding="utf-8")
            cmd = [
                "/usr/bin/unshare", "--user", "--map-root-user", "--net",
                str(self.bwrap), "--unshare-user", "--unshare-ipc", "--unshare-pid",
                "--unshare-uts", "--disable-userns", "--die-with-parent", "--new-session",
                "--clearenv", "--setenv", "PATH", "/usr/bin", "--ro-bind", "/usr", "/usr",
                "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
                "--ro-bind", str(self.root), "/lean", "--ro-bind", str(path), "/tmp/Claim.lean",
                "--chdir", "/tmp",
            ]
            if self.mathlib:
                paths = []
                for index, library in enumerate(self.libraries):
                    mount = f"/mathlib/{index}"
                    cmd.extend(("--ro-bind", str(library), mount))
                    paths.append(mount)
                cmd.extend(("--setenv", "LEAN_PATH", ":".join(paths)))
            cmd.extend(("--", "/usr/bin/prlimit", "--as=4294967296", "--cpu=10", "--fsize=524288",
                        "--", "/lean/bin/lean", "-j", "1", "--json", "/tmp/Claim.lean"))
            try:
                with (Path(tmp) / "output").open("wb+") as output:
                    process = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=output,
                                             stderr=subprocess.STDOUT, cwd=tmp, timeout=timeout)
                    output.seek(0)
                    lines = output.read(524288).decode("utf-8", errors="replace").splitlines()
            except subprocess.TimeoutExpired:
                return {"status": "timed_out"}
            except OSError:
                return {"status": "unavailable"}
        messages = []
        for line in lines:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if isinstance(message, dict) and isinstance(message.get("data"), str):
                messages.append(message)
        if not messages and process.returncode:
            return {"status": "unavailable"}
        return {"returncode": process.returncode, "messages": messages}

    def _proof(self, proposition, timeout, *, use_mathlib=True):
        body = Path(__file__).with_name("merlin_claim.lean").read_text(encoding="utf-8")
        if self.mathlib and use_mathlib:
            body = body.replace("import Lean\n", "import Mathlib.Tactic.NormNum\nimport Mathlib.Tactic.Ring\n", 1)
            body = body.replace("first | decide", "first | decide | (repeat intro; ring) | norm_num")
        command = json.dumps(proposition, ensure_ascii=False)
        source = body + f"\nmerlin_verify {command}\n#check merlin_claim\n#print axioms merlin_claim\n"
        receipt = {"proposition": proposition, "lean": "4.19.0",
                   "library": "Mathlib" if self.mathlib and use_mathlib else "Lean",
                   "source_sha256": hashlib.sha256(source.encode()).hexdigest()}
        result = self._invoke(source, timeout)
        if "status" in result:
            return {**receipt, **result}
        messages = result["messages"]
        info = [m["data"] for m in messages if m.get("severity") == "information"]
        audit = [x for x in info if x.startswith("'merlin_claim' ")]
        formal = next((x for x in info if x.startswith("merlin_claim ")), None)
        axioms = []
        if len(audit) == 1 and audit[0] != "'merlin_claim' does not depend on any axioms":
            match = re.fullmatch(r"'merlin_claim' depends on axioms: \[([^\]]*)\]", audit[0])
            axioms = [name.strip() for name in match[1].split(",")] if match else ["unrecognized audit"]
        errors = [m["data"][:700] for m in messages if m.get("severity") in {"error", "warning"}]
        receipt.update(formal_statement=formal, axioms=axioms)
        if result["returncode"] or errors or len(audit) != 1 or not formal:
            return {**receipt, "status": "unproved", "diagnostics": errors[:2]}
        if any(name not in STANDARD_AXIOMS for name in axioms):
            return {**receipt, "status": "assumptions", "diagnostics": errors[:2]}
        return {**receipt, "status": "proved"}

    def claim(self, proposition, timeout=8):
        proposition = proposition.strip()
        if not proposition or len(proposition) > 1400 or any(ord(c) < 32 and c not in "\r\n\t" for c in proposition):
            return {"status": "unsupported", "detail": "Supply one Lean proposition of at most 1,400 characters."}
        if not self.ready:
            return {"status": "unavailable", "proposition": proposition}
        return self._proof(proposition, timeout)

    def calculate(self, sides, timeout=8):
        expression = " = ".join(sides)
        if not self.ready:
            return {"status": "unavailable", "proposition": expression}
        if len(sides) == 2:
            statement = f"({sides[0]} : Int) = ({sides[1]} : Int)"
            result = self._proof(statement, timeout / 2, use_mathlib=False)
            if result["status"] == "unproved":
                negative = self._proof(f"¬ ({statement})", timeout / 2, use_mathlib=False)
                if negative["status"] == "proved":
                    return {**negative, "status": "disproved", "original_claim": statement}
            return result

        source = f"import Lean\nset_option maxRecDepth 1000\n#reduce (({expression}) : Int)\n"
        result = self._invoke(source, timeout / 2)
        if "status" in result:
            return {**result, "proposition": expression}
        for message in result["messages"]:
            match = re.fullmatch(r"Int\.(ofNat|negSucc) (\d+)", message["data"])
            if result["returncode"] == 0 and message.get("severity") == "information" and match:
                value = int(match[2]) if match[1] == "ofNat" else -1 - int(match[2])
                proof = self._proof(f"(({expression}) : Int) = ({value} : Int)",
                                    timeout / 2, use_mathlib=False)
                return {**proof, "value": str(value)} if proof["status"] == "proved" else proof
        return {"status": "unproved", "proposition": expression, "diagnostics": [
            m["data"][:700] for m in result["messages"] if m.get("severity") == "error"][:2]}
