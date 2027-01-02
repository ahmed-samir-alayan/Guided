"""Run the portable regression suite, stopping at the first failure."""
import os, re, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
TESTS = ('quality', 'test_outcome', 'test_performance', 'test_target', 'test_feedback',
         'test_visual', 'test_composition', 'test_insertion', 'test_continuity',
         'test_directions', 'test_landing', 'test_capacity', 'test_cue')

def main():
    if not __debug__ or os.getenv('PYTHONOPTIMIZE'):
        raise SystemExit("Disable Python optimization to enable test assertions.")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    if not env.get('GUIDED_CHROMIUM'):
        with sync_playwright() as pw:
            env['GUIDED_CHROMIUM'] = pw.chromium.executable_path
    if not Path(env['GUIDED_CHROMIUM']).is_file():
        raise SystemExit("Run python -m playwright install chromium or set GUIDED_CHROMIUM to your browser executable.")
    skill = (Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parent / 'guided-ui-ux')
    if not (skill / 'SKILL.md').is_file():
        raise SystemExit("Missing SKILL.md in " + str(skill))
    total = 0
    for name in TESTS:
        job = subprocess.run([sys.executable, str(HERE/(name+'.py')), str(skill)],
                             cwd=HERE.parent, env=env, text=True, encoding='utf-8',
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if job.returncode:
            print(job.stdout)
            raise SystemExit(name + " failed")
        line = job.stdout.strip().splitlines()[-1]
        print(name, line, flush=True)
        total += int(re.search(r'\d+',line).group())
    print(f'{total} checks passed across {len(TESTS)} suites.')

if __name__ == '__main__':
    main()
