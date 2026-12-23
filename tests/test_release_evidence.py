"""Counterexamples for the release gate; never need production credentials."""
import json
import shutil
from pathlib import Path

import pytest
import yaml

from verification.check_release import Evidence, Mismatch, artifact_checks
from verification.source_oracle import ROOT, registered_profile, retail, source_contract, synthetic_accounts


def test_one_deployment_path_and_it_cannot_outrun_verification():
    workflows = list((ROOT / ".github/workflows").glob("*.yml"))
    publishers = [p for p in workflows if "actions/deploy-pages@" in p.read_text()]
    assert publishers == [ROOT/".github/workflows/quality.yml"], "Pages has a publisher independent of the metric gate"
    jobs = yaml.safe_load(publishers[0].read_text())["jobs"]
    assert jobs["deploy"]["needs"] == "verify" and "refs/heads/main" in jobs["deploy"]["if"]
    steps = jobs["verify"]["steps"]
    commands = [s.get("run","") for s in steps]
    checker = next(i for i,x in enumerate(commands) if "python -m verification.check_release" in x)
    builder = next(i for i,x in enumerate(commands) if "scripts/build_public_tour.py" in x)
    upload = next(i for i,x in enumerate(steps) if "actions/upload-pages-artifact@" in x.get("uses",""))
    assert builder < checker < upload and not steps[checker].get("continue-on-error")
    assert "--artifact" in commands[checker] and "nextgen-pages" in str(steps[upload]["with"]["path"])


def test_rejects_reintroduced_line_grain_credit_and_stale_sample(tmp_path):
    contract=source_contract(); totals,months=retail(contract["scopes"])
    all_rows=totals["all"]
    assert all_rows["rows"]==100000 and totals["credit-only"]["net"]==0
    assert totals["credit-only"]["gross"]>0 and totals["empty-day"]["rows"]==0
    witness=Evidence()
    for key,truth,drift in [("orders",all_rows["orders"],all_rows["rows"]),("gross-as-net",all_rows["net"],all_rows["gross"])]:
        with pytest.raises(Mismatch,match=key):
            witness.equal(key,truth,drift)
    path=tmp_path/"business-rules.html"
    shutil.copyfile(ROOT/"public-demo/business-rules.html",path)
    accounts,profile=synthetic_accounts(),registered_profile()
    artifact_checks(witness,tmp_path,all_rows,accounts,profile)
    # Local disposable copy: change a real visible, worked KPI, not its expected fixture.
    old=path.read_text()
    path.write_text(old.replace(">2,129,427.54<",">2,217,092.28<"))
    with pytest.raises(Mismatch,match="staged-guide/net"):
        artifact_checks(witness,tmp_path,all_rows,accounts,profile)


def test_reference_oracle_import_boundary():
    import ast
    # The reference must remain independently computable from reviewed files.
    # A future contributor cannot silence a mismatch by importing the production math.
    tree = ast.parse((ROOT/"verification/source_oracle.py").read_text())
    allowed = {"csv","hashlib","json","collections","dataclasses","decimal","pathlib","yaml"}
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        if isinstance(node,ast.ImportFrom):
            assert not node.level
            imports.add(node.module.split(".")[0])
    assert imports <= allowed, f"Reference imported non-oracle code: {sorted(imports-allowed)}"
