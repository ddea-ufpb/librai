"""AC-4: o deploy só publica o commit que passou no CI, num push para a main deste repositório.

Teste estático do YAML; a execução real acontece no GitHub após o push.
"""

import re
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[3]
DEPLOY = RAIZ / ".github/workflows/deploy.yml"
HEAD_SHA = "${{ github.event.workflow_run.head_sha }}"


@pytest.fixture(scope="module")
def workflow():
    return yaml.safe_load(DEPLOY.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def job(workflow):
    assert list(workflow["jobs"]) == ["publicar"]
    return workflow["jobs"]["publicar"]


def _passos_de_build(job):
    return [p for p in job["steps"] if p.get("uses", "").startswith("docker/build-push-action@")]


def test_gatilho_e_so_a_conclusao_do_ci_na_main(workflow):
    gatilho = workflow[True]  # PyYAML lê a chave "on" como True
    assert gatilho == {
        "workflow_run": {"workflows": ["CI"], "types": ["completed"], "branches": ["main"]}
    }


def test_job_exige_ci_verde_push_e_mesmo_repositorio(job):
    condicao = " ".join(job["if"].split())
    assert "github.event.workflow_run.conclusion == 'success'" in condicao
    assert "github.event.workflow_run.event == 'push'" in condicao
    assert "github.event.workflow_run.head_repository.full_name == github.repository" in condicao
    assert condicao.count("&&") == 2 and "||" not in condicao


def test_permissoes_minimas(workflow, job):
    assert workflow["permissions"] == {}
    assert job["permissions"] == {"contents": "read", "packages": "write"}


def test_checkout_do_commit_que_passou_no_ci(job):
    checkout = next(p for p in job["steps"] if p.get("uses", "").startswith("actions/checkout@"))
    assert checkout["with"]["ref"] == HEAD_SHA
    assert checkout["with"]["persist-credentials"] is False


def test_publica_api_e_web_com_tags_do_commit(job):
    builds = _passos_de_build(job)
    assert [b["with"]["file"] for b in builds] == ["app/api/Dockerfile", "app/web/Dockerfile"]
    for build, servico in zip(builds, ["api", "web"], strict=True):
        assert build["with"]["push"] is True
        assert build["with"]["tags"].splitlines() == [
            f"ghcr.io/ddea-ufpb/librai-{servico}:sha-{HEAD_SHA}",
            "${{ steps.topo.outputs.latest == 'true' && "
            f"'ghcr.io/ddea-ufpb/librai-{servico}:latest' || '' }}}}",
        ]
        assert f"org.opencontainers.image.revision={HEAD_SHA}" in build["with"]["labels"]


def test_latest_so_se_o_commit_for_o_topo_da_main(job):
    passos = job["steps"]
    topo = next(i for i, p in enumerate(passos) if p.get("id") == "topo")
    primeiro_build = passos.index(_passos_de_build(job)[0])
    assert topo < primeiro_build
    assert passos[topo]["env"]["HEAD_SHA"] == HEAD_SHA
    assert "repos/$REPO/commits/main" in passos[topo]["run"]


def test_nenhum_segredo_alem_do_github_token():
    texto = DEPLOY.read_text(encoding="utf-8")
    assert set(re.findall(r"secrets\.([A-Za-z_][A-Za-z0-9_]*)", texto)) == {"GITHUB_TOKEN"}


def test_actions_fixadas_por_versao_maior(job):
    for passo in job["steps"]:
        if "uses" in passo:
            assert re.fullmatch(r"[\w.-]+/[\w.-]+@v\d+", passo["uses"]), passo["uses"]
