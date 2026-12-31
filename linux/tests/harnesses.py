#!/usr/bin/env python3
"""Runs every harness of the project, tests/*harness.py, on Linux.

	python3 linux/tests/harnesses.py nvda|linda

CLASSICSPEECH_NVDA_MASTER names the source of NVDA, or of Linda, which is NVDA's own source brought to Linux. With Linda's
three checks must fail, for the reasons in LINDA. Anything else that fails is a fault, and so is one of the three that passes.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
#: The checks about NVDA's own source that are not true of Linda's, and why that is right.
LINDA = {
	"test_nvda_master_checkout_is_present_and_identifiable": "Linda's branch is not called master",
	"test_nvda_master_braille_input_reaches_the_shared_typed_entry_path": (
		"Linda sends characters typed on a braille display as an event, which arrives at the same place"),
	"test_runtime_code_imports_only_modules_nvda_ships": (
		"screenBitmap and IAccessibleHandler are only in NVDA; linux/tests/harnesses.py checks that nothing else is missing"),
}
#: What the last of them may say is missing. Neither is imported in Linda: _speech_core/linda.py answers there.
MISSING = {"_speech_core/default_button_appearance.py imports screenBitmap", "_speech_core/dialog_helpers.py imports IAccessibleHandler"}


def main():
	expected = LINDA if sys.argv[1] == "linda" else {}
	bad, seen, count = [], set(), 0
	for path in sorted((ROOT / "tests").glob("*harness.py")):
		done = subprocess.run([sys.executable, str(path), "-v"], capture_output=True, text=True, cwd=ROOT, timeout=600)
		out = done.stdout + done.stderr
		failed = set(re.findall(r"^(?:FAIL|ERROR): (\w+)", out, re.M))
		ran = re.search(r"^Ran (\d+) tests?", out, re.M)
		count += int(ran[1]) if ran else 0
		print(f"{path.name}: {ran[0] if ran else 'ran'}, exit code {done.returncode}{', failed: ' + ', '.join(sorted(failed)) if failed else ''}")
		unexpected = failed - set(expected)
		if unexpected or (done.returncode and not failed):
			bad.append(path.name)
			print(out[-6000:])
		seen |= failed & set(expected)
		if "test_runtime_code_imports_only_modules_nvda_ships" in failed:
			missing = {re.sub(r":\d+", "", one) for one in re.findall(r"'([\w/.]+:\d+ imports \w+)'", out)}
			if missing - MISSING:
				bad.append(f"{path.name}: {sorted(missing - MISSING)}")
	for name in sorted(seen):
		print(f"  expected with Linda's source: {name}: {expected[name]}")
	bad += [f"{name} passed, and was expected to fail" for name in expected if name not in seen]
	print(f"{count} tests. {'Wrong: ' + '; '.join(bad) if bad else 'Everything is as it should be.'}")
	return bool(bad)


if __name__ == "__main__":
	sys.exit(main())
