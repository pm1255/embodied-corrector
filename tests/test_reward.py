import json
from types import SimpleNamespace

import pytest
import requests

from ec_verl.reward import SemanticJudge, compute_score
from ec_verl.schema import format_response

REFERENCE = {"Judge": "failure", "Cause": "miss", "Sub": "retry", "Fine": "verify"}
SCORES = {"Judge": 1, "Cause": 0.75, "Sub": 0.5, "Fine": 0}


@pytest.fixture
def judge(monkeypatch):
    monkeypatch.setenv("EC_JUDGE_API", "https://judge.invalid/v1/chat/completions")
    monkeypatch.setenv("EC_JUDGE_MODEL", "independent-judge")
    monkeypatch.setenv("EC_JUDGE_API_KEY", "test-secret")
    return SemanticJudge()


def reply(content, finish="stop"):
    choice = {"message": {"content": content}, "finish_reason": finish}
    return SimpleNamespace(
        status_code=200, json=lambda: {"choices": [choice], "model": "revision"}
    )


def test_enforce_model_configuration(monkeypatch):
    monkeypatch.delenv("EC_JUDGE_MODEL", raising=False)
    with pytest.raises(ValueError, match="EC_JUDGE_MODEL"):
        SemanticJudge()


def test_score_comes_only_from_judge(judge, monkeypatch):
    sent = []

    def post(url, **args):
        assert url == judge.api
        assert args["headers"]["Authorization"] == "Bearer test-secret"
        assert args["allow_redirects"] is False
        assert args["json"]["model"] == judge.model
        sent.append(json.loads(args["json"]["messages"][1]["content"]))
        return reply(json.dumps(SCORES))

    monkeypatch.setattr(requests, "post", post)
    candidate = format_response(REFERENCE)
    result = judge.score(candidate, REFERENCE)
    assert sent == [{"reference": REFERENCE, "candidate": candidate}]
    assert result["fields"] == SCORES
    assert result["reward"] == 0.5625
    assert result["format_valid"] == 1 and result["joint"] == 0
    assert result["judge_model"] == "revision"
    assert "test-secret" not in json.dumps([judge.metadata(), sent, result])
    label = {"target": REFERENCE, "private": "never send"}
    assert compute_score(None, "Reward: 1", json.dumps(label)) == result["reward"]
    assert sent[-1] == {"reference": REFERENCE, "candidate": "Reward: 1"}


@pytest.mark.parametrize(
    "content",
    [
        "invalid JSON",
        "{}",
        "[]",
        json.dumps({**SCORES, "extra": 1}),
        json.dumps(SCORES)[:-1] + ', "Sub": 1}',
        *(
            json.dumps({**SCORES, "Fine": v})
            for v in (-1, 1.1, True, "1", None, float("nan"))
        ),
    ],
)
def test_invalid_judgment_is_never_a_score(judge, monkeypatch, content):
    monkeypatch.setattr(requests, "post", lambda *a, **kw: reply(content))
    with pytest.raises(ValueError):
        judge.score("candidate", REFERENCE)


def test_truncated_judgment(judge, monkeypatch):
    monkeypatch.setattr(
        requests, "post", lambda *a, **kw: reply(json.dumps(SCORES), "length")
    )
    with pytest.raises(ValueError, match="complete"):
        judge.score("candidate", REFERENCE)


def test_service_failure_never_falls_back(judge, monkeypatch):
    waits = []
    monkeypatch.setattr("ec_verl.reward.time.sleep", waits.append)
    monkeypatch.setattr(
        requests, "post", lambda *a, **kw: SimpleNamespace(status_code=503)
    )
    with pytest.raises(RuntimeError, match="503"):
        judge.score(format_response(REFERENCE), REFERENCE)
    assert waits == [1, 2]


def test_evaluation_and_nepo_share_judge(judge, monkeypatch, tmp_path):
    import torch
    from ec_verl.evaluate import evaluate
    from ec_verl.nepo import NEPOConfig
    from ec_verl.schema import Example
    from ec_verl.train import collect_rollouts

    monkeypatch.setattr(requests, "post", lambda *a, **kw: reply(json.dumps(SCORES)))
    row = Example(
        "id", "traj", "operation", "task", "", "observation", target=REFERENCE
    )
    text = format_response(REFERENCE)
    io = SimpleNamespace(
        device="cpu",
        tokenizer=SimpleNamespace(
            decode=lambda ids, **kw: "".join(map(chr, ids)),
            encode=lambda s, **kw: list(map(ord, s)),
        ),
        encode=lambda row: [],
        append=lambda prefix, ids: prefix + ids,
        generate=lambda *args, **kw: (list(map(ord, text)), text),
        token_stats=lambda prompt, ids, **kw: (
            torch.zeros(1, len(ids)),
            torch.ones(1, len(ids)),
        ),
    )
    summary = evaluate(io, [row], tmp_path, judge=judge)
    _, records, batch, _ = collect_rollouts(io, row, 2, 160, NEPOConfig(), judge)
    assert summary["grader"] == judge.metadata()
    assert summary["overall"]["reward"] == 0.5625
    assert batch.batch["token_level_rewards"].sum(dim=1).tolist() == [0.5625, 0.5625]
    saved = json.loads((tmp_path / "predictions.jsonl").read_text())
    assert saved["fields"] == records[0]["scores"]["fields"] == SCORES
    assert saved["judge_model"] == "revision"
