"""Verify prompt/route separation, without network or inference."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import image_route
from image_prompt import render
from image_route import select

ROOT = Path(__file__).parent


def ready(*models, gpu=True):
    return {"ok": True, "gpu": gpu, "models": list(models)}


def route(operation="t2i", provider="auto", goal="general", local=False,
          requirements=(), models=None, gpt=False, cloud=True):
    keys = {"AGNES_API_KEY": cloud, "AIPING_API_KEY": cloud}
    return select(operation, provider, goal, local, requirements, keys, models or {}, gpt)


def test_prompt_can_be_copied_without_losing_exact_constraints():
    out = render({"subject": "水墨荷花", "aspect": "1:1", "background": "透明",
                  "exact_text": ["云梭"], "variants": ["藏蓝", "浅灰"]})
    assert out["stage"] == "prompt_only" and len(out["prompts"]) == 2
    assert all("透明" in line and "云梭" in line and "1:1" in line for line in out["prompts"])
    assert "provider" not in out


def test_prompt_rejects_route_controls():
    with pytest.raises(ValueError, match="provider"):
        render({"subject": "lotus", "provider": "gpt"})


def test_prompt_cli_works_without_providers():
    run = subprocess.run([sys.executable, str(ROOT / "image_prompt.py"), "-", "--language", "en"],
                         input='{"subject":"lotus","background":"transparent"}',
                         encoding="utf-8", capture_output=True, check=True, timeout=10)
    assert "Background: transparent" in json.loads(run.stdout)["prompts"][0]


def test_explicit_gpt_requires_host_tool_and_never_falls_back():
    assert route(provider="gpt")["stage"] == "blocked"
    result = route(provider="gpt", gpt=True, cloud=False, requirements=("transparent",))
    assert result["runner"] == "host_image_generation" and result["model"] is None


def test_local_only_never_falls_back_without_cuda():
    result = route(local=True, models=ready("Boogu-Image-0.1-Base", gpu=False), gpt=True)
    assert result["stage"] == "blocked"
    assert result["candidates"] == [{"provider": "boogu", "ready": False, "reason": "cuda_unavailable"}]
    assert route(provider="agnes", local=True)["reason"] == "local_only"


def test_selects_installed_boogoo_variant_for_speed_or_edit():
    result = route(goal="speed", models=ready("Boogu-Image-0.1-Base", "Boogu-Image-0.1-Turbo-fp8"))
    assert result["model"] == "Boogu-Image-0.1-Turbo-fp8" and result["turbo"] and result["quantized"]
    assert result["transfers_inputs_to_service"] is False
    assert route("ti2i", "boogu", models=ready("Boogu-Image-0.1-Base"))["stage"] == "blocked"


def test_required_capability_not_silently_removed():
    assert route("ti2i", "kolors")["stage"] == "blocked"
    assert route(provider="gpt", gpt=True, goal="repeatable")["stage"] == "blocked"
    assert route(provider="boogu", models=ready("Boogu-Image-0.1-Base"),
                 requirements=("transparent",))["stage"] == "blocked"

def test_conflicting_local_and_cloud_provider_exits_without_probes(monkeypatch, capsys):
    def unexpected_check():
        pytest.fail("blocked routing should not check credentials or local models")

    monkeypatch.setattr(image_route.doctor, "check_boogu", unexpected_check)
    monkeypatch.setattr(image_route.doctor, "check_keys", unexpected_check)
    monkeypatch.setattr(sys, "argv", ["image_route.py", "t2i", "--provider", "agnes", "--local-only"])

    assert image_route.main() == 1
    assert json.loads(capsys.readouterr().out)["reason"] == "local_only"
