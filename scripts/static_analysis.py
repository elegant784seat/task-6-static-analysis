"""Run the required checks in order and save their output as Markdown."""

from pathlib import Path
import platform
import shlex
import subprocess
import sys


def main() -> int:
    checks = [
        (
            "Black",
            [
                "-m",
                "black",
                "--check",
                "--diff",
                "src",
                "tests",
                "scripts",
                "vulture_whitelist.py",
            ],
        ),
        ("Flake8", ["-m", "flake8", "src", "--extend-ignore=CCR001"]),
        (
            "Cognitive complexity",
            ["-m", "flake8", "src", "--select=CCR001", "--max-cognitive-complexity=7"],
        ),
        ("Pyrefly", ["check"]),
        ("Vulture", ["-m", "vulture", "src", "vulture_whitelist.py"]),
        ("Bandit", ["-m", "bandit", "-r", "src"]),
        ("pytest", ["-m", "pytest", "-q"]),
    ]

    with Path("static-analysis.md").open("w", encoding="utf-8") as report:
        report.write("# Статический анализ и тесты\n\n")
        report.write(f"Python {platform.python_version()}, {platform.platform()}\n\n")
        for index, (title, args) in enumerate(checks, start=1):
            executable = "pyrefly" if title == "Pyrefly" else sys.executable
            label = "pyrefly" if title == "Pyrefly" else "python"
            command = shlex.join([label, *args])
            print(f"\n[{index}/{len(checks)}] {command}", flush=True)
            result = subprocess.run(
                [executable, *args],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                errors="replace",
            )
            output = result.stdout.rstrip()
            print(output)
            report.write(
                f"## {index}. {title}\n\n"
                f"Команда `{command}`\n\n"
                f"Код возврата **{result.returncode}**\n\n"
            )
            if output:
                report.write(f"~~~~text\n{output}\n~~~~\n\n")
            else:
                report.write("Консольный вывод пуст.\n\n")
            if result.returncode:
                remaining = ", ".join(name for name, _ in checks[index:])
                if remaining:
                    report.write(f"Пропущены после ошибки: {remaining}.\n")
                return result.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
