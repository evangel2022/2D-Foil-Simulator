"""B6 stage B: verify the 38 release files against the B5 SHA256 manifest."""
import hashlib
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = r"E:\AI-Lab\2D-Foil-Simulator"

# {path: (size, sha256)} — copied verbatim from DSH-2DFOIL-B5-STAGE-REPORT.md §9
MANIFEST = {
    ".gitignore": (179, "22FEA7E57C7EBFB0BA59B8DA9F4195D2BBC8D52E4B71EFFF11E9E7A90BCA1F52"),
    "LICENSE": (11382, "F0781255AF70BD80D7B07F1DC7968E62090868664E17FA0EE200907267C1C6B3"),
    "README.md": (12956, "F31B7CF1A60C4F3B091C7A18852BF8E3B1CC28C489E4247F1FF6D1EC69DD536D"),
    "pyproject.toml": (508, "BA10D00580E4A9B823E88BF471C19543CF014A4492B76EEAA2F3AC290ED03AB8"),
    "START-DEMO.bat": (1529, "A3FD3CF960E2308F8845494EEEF94335DC48C52D3394278CEE19AFF57944D2CD"),
    "demo/index.html": (64457, "D499C1837600D5865F0E450AE5416FB4FAF21772DECDEDF5B92308571E292576"),
    "demo/server.py": (19872, "1A455DFD315609BABB7FB365F189F66E482D832F0EB2F82EDBCF3A42F130DF01"),
    "src/foil_core/__init__.py": (285, "0A0F60D769079F9A5889A376294CD5D7344872FA022CB7150E39810A7AC2FB79"),
    "src/foil_core/allen_cahn.py": (16851, "3B820917EEF53EA36076E97179353CDA8DF2845522348530D16E5B093E9EAEF7"),
    "src/foil_core/laplace_beltrami.py": (12099, "FEA5B90031AD7F040A7EC17BC48824AB7511A15FBDC6713498086F5200D1AA4C"),
    "src/foil_core/spectral.py": (11823, "E81A316BB86AB495C3BE37ECA30D99B8882743E56500737AA6191756B12A01A1"),
    "tests/test_b1_01_corrections.py": (9809, "CAE7C0F7FFA5055AB67B97740DF3291E428EB48FC6FEAE3785CA3CD26862DEC9"),
    "tests/test_b1_02_spectral_benchmarks.py": (11917, "A08BF700E24EF1D244960D18E426495C94B7D7F4DEBECD804E7D29CCC505CEDA"),
    "tests/test_b1_03_allen_cahn.py": (8237, "EC8B1CAAC0B50E4B044ACCF3FFD6A6A3F57FCBADD452FFB14486544636D8F3AD"),
    "tools/b3_test.py": (4546, "39793E144D9F1FAEEC30FA73BDB71200DE886A6D1C77B6509EE05A21F05E1963"),
    "tools/e2e_test.py": (5254, "B784B2D49FF474F2DC7613BED19A1BDFDD0E0C3448938CD13587E055C2B949E1"),
    "tools/evidence.py": (10412, "D622FECAD53645A4B92171CA972BD2481EC0D691D3183514D20F142537009A48"),
    "tools/probe_page.py": (5169, "454720ADB3BF73E55B949990C96BD7E5317B0503426906E0B52E2DAD86CA139C"),
    "tools/shoot_investor.py": (5220, "4780909C309FB2D23E11CB229DA0F7E2A76F10820D4467FD01B26FE1788D14D8"),
    "tools/shoot_scenarios.py": (4143, "DCF1C0B111B2697DA9B122481334787F444146FFE9DD9C475A6549134D7E49DA"),
    "docs/investor/PROJECT-PITCH.md": (5886, "00DC4A2C430CCDEFE5D3A2D907684E4479D7BB4BB27F4AA497A8ACB2CBB7AEBC"),
    "docs/investor/TECHNOLOGY.md": (12537, "55950EF5675D2868E938BAEB0D7211C60BF4D2E51D674FA86BA09DBF9462B993"),
    "docs/investor/DEMO-SCRIPT.md": (8185, "7799688E2B15EE90347A21065013FB90C92AA188BDFCB302BA4E32ADA7D3D430"),
    "docs/investor/ROADMAP.md": (6625, "866B3142C881E85DC72CF8C12F34A62D1D38039CD1478A7DD774064945EE1FE6"),
    "docs/investor/FAQ.md": (8823, "05BFC24F05A3BED7C87D72B5DD7B09E4B941EED8760D67228473B904FF304D41"),
    "docs/screenshots/b3-workbench.png": (214591, "00ABB3CC6B1A20E490ABB6549BB3AD55D9C9621C675E02B32129334FB3DAC2A0"),
    "docs/screenshots/b3-scene-isotropic.png": (214591, "00ABB3CC6B1A20E490ABB6549BB3AD55D9C9621C675E02B32129334FB3DAC2A0"),
    "docs/screenshots/b3-scene-anisotropic.png": (217662, "BABC0C3010CF862001576244A8251A46DD444EF1EC7E9DAAB65CBBB681770610"),
    "docs/screenshots/b3-scene-near-singular.png": (209510, "8C0A5C6F24FF745F867CF8293FD58B9C5ECBAD6D986B309F6261B74F876B8B0A"),
    "docs/screenshots/inv-01-intro.png": (112224, "67737F8EA5B37A9FD3FF5ECE7EBEA98A15BE0E57B887993EFEE609C23608881B"),
    "docs/screenshots/inv-02-problem.png": (280880, "39644EF740325E640FA7B391456322F225C6B8F5850DAA45F31D29852A859045"),
    "docs/screenshots/inv-03-viz.png": (105347, "F553890FF7D0DB5CD894F7A685E5A6572793D7D7094EC0AF0B77CFD3A8F48045"),
    "docs/screenshots/inv-04-params.png": (106331, "B006E8DEEBA390C58CC7ECBEA604A0A7E13C3502F421D7A2022EDD55BF75A054"),
    "docs/screenshots/inv-05-spectral.png": (278008, "C76117F0226C5D18CE6D1E11BCFB7C54FB5167E73A9D8F0BE8753B6160D3BEE3"),
    "docs/screenshots/inv-06-compare.png": (224849, "D84CFF1C3C1DF4BEFE7F5CD00074E15F89666448DEA273B430C7AF56EBCE42DD"),
    "docs/screenshots/inv-07-arch.png": (106222, "AFD4756A9AF81F417859C6B132A8E472E968EE53132D10D096AEAD148B53E633"),
    "docs/screenshots/inv-08-value.png": (108046, "8FFF8F5688D27B3555FAA9448069A5551092E5759566B51B0CB86BEA6783DA54"),
    "DSH-2DFOIL-B4-STAGE-REPORT.md": (21077, "F1D5810148A99B4D7FD58BBFD366C6CAD6497F955157AE0E2AAF06126CF3F415"),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    ok = diff_missing = diff_hash = extra = 0
    print(f"{'file':<46} {'size':>8} {'sha256':>8} {'status'}")
    print("-" * 92)
    for rel, (size, digest) in sorted(MANIFEST.items()):
        full = os.path.join(ROOT, rel.replace("/", os.sep))
        if not os.path.isfile(full):
            print(f"{rel:<46} {size:>8} {'':>8} MISSING")
            diff_missing += 1
            continue
        actual_size = os.path.getsize(full)
        actual_hash = sha256(full)
        size_ok = actual_size == size
        hash_ok = actual_hash == digest
        if size_ok and hash_ok:
            ok += 1
            status = "OK"
        else:
            diff_hash += 1
            status = f"MISMATCH(size {actual_size}, {actual_hash[:16]})"
        print(f"{rel:<46} {actual_size:>8} {actual_hash[:8]:>8} {status}")

    print("-" * 92)
    print(f"total in manifest : {len(MANIFEST)}")
    print(f"verified OK       : {ok}")
    print(f"missing           : {diff_missing}")
    print(f"hash mismatch     : {diff_hash}")

    # --- files on disk that are NOT in the manifest ---
    print("\n=== files on disk NOT in the manifest ===")
    skip_dirs = {"__pycache__", ".pytest_cache", ".git"}
    found_extra = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
            if rel not in MANIFEST:
                found_extra.append((rel, os.path.getsize(full)))
    if found_extra:
        for rel, size in sorted(found_extra):
            print(f"  EXTRA: {rel}  ({size} B)")
        extra = len(found_extra)
    else:
        print("  (none)")
    print(f"extra files: {extra}")

    # --- ignored dirs still present on disk ---
    print("\n=== ignored dirs present (will NOT be staged) ===")
    for dirpath, dirnames, _ in os.walk(ROOT):
        for d in list(dirnames):
            if d in skip_dirs and d != ".git":
                full = os.path.join(dirpath, d)
                print(f"  {os.path.relpath(full, ROOT)}")

    return 0 if (diff_missing == 0 and diff_hash == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
