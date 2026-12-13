"""The route check must not call a route mapped when the release's handler for it is gone."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def check_routes() -> ModuleType:
    return _script("check_routes")


def _controllers(tmp_path: Path, methods: str, *, constants: str = "") -> Path:
    (tmp_path / "C.java").write_text(f"@RestController\npublic class C {{\n{methods}\n}}\n")
    if constants:
        (tmp_path / "PagePaths.java").write_text(
            f"public final class PagePaths {{\n{constants}\n}}\n"
        )
    return tmp_path


def _mapped(module: ModuleType, directory: Path, path: str, selector: str | None) -> bool:
    unmapped, _ = module.unmapped_routes(directory, [("get", path, selector)])
    return not unmapped


def test_a_constant_of_another_file_is_resolved_and_is_no_wildcard(
    check_routes: ModuleType, tmp_path: Path
) -> None:
    directory = _controllers(
        tmp_path,
        "  @GetMapping(PagePaths.DOC)\n  public void doc() {}",
        constants='  public static final String DOC = "/api-doc";',
    )
    assert _mapped(check_routes, directory, "/api-doc", None)
    assert not _mapped(check_routes, directory, "/no-such-route", None)


def test_an_unresolved_constant_maps_nothing(check_routes: ModuleType, tmp_path: Path) -> None:
    directory = _controllers(tmp_path, "  @GetMapping(Elsewhere.DOC)\n  public void doc() {}")
    assert not _mapped(check_routes, directory, "/no-such-route", None)


@pytest.mark.parametrize("selector", ["count", "for=groups", "disposition=attachment"])
def test_a_plain_handler_does_not_serve_a_selector_it_never_reads(
    check_routes: ModuleType, tmp_path: Path, selector: str
) -> None:
    directory = _controllers(tmp_path, '  @GetMapping("/a")\n  public void list() {}')
    assert not _mapped(check_routes, directory, "/a", selector)


def test_a_key_the_handler_reads_is_served(check_routes: ModuleType, tmp_path: Path) -> None:
    directory = _controllers(
        tmp_path,
        '  @GetMapping("/a")\n  public void list(@RequestParam(required = false) String start,\n'
        '      @RequestParam("for") String why) {}',
    )
    assert _mapped(check_routes, directory, "/a", "start&for=ui")
    assert not _mapped(check_routes, directory, "/a", "end")


@pytest.mark.parametrize("condition", ['"!target"', '"target!=x"'])
def test_a_negated_condition_excludes_the_request(
    check_routes: ModuleType, tmp_path: Path, condition: str
) -> None:
    directory = _controllers(
        tmp_path,
        f'  @GetMapping(path = "/a", params = {{"action=copy", {condition}}})\n'
        "  public void copy() {}",
    )
    assert _mapped(check_routes, directory, "/a", "action=copy")
    assert not _mapped(check_routes, directory, "/a", "action=copy&target=x")


def test_the_recorded_line_is_the_one_spring_would_pick(
    check_routes: ModuleType, tmp_path: Path
) -> None:
    directory = _controllers(
        tmp_path,
        '  @GetMapping(path = "/a", params = "type")\n  public void any() {}\n'
        '  @GetMapping(path = "/a", params = "type=NQE")\n  public void nqe() {}',
    )
    route = ("get", "/a", "type=NQE")
    _, mapped = check_routes.unmapped_routes(directory, [route])
    assert mapped[route][1] == 5


def test_a_compatibility_key_read_by_a_generator_is_found(tmp_path: Path) -> None:
    check_line = _script("check_line")
    for folder in ("spec", "scripts", "src", "docs"):
        (tmp_path / folder).mkdir()
    (tmp_path / "README.md").write_text("# SDK\n")
    (tmp_path / "scripts" / "gen.py").write_text('key = "x-' + 'compat-operations"\n')
    assert any("scripts/gen.py" in line for line in check_line.find_compat_layer(tmp_path))
