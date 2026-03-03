import subprocess
import sys


def test_cli_help_returns_quickly():
    result = subprocess.run(
        [sys.executable, "-m", "energy_ops_control_tower.cli", "--help"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0
    assert "Energy Operations Control Tower" in result.stdout
