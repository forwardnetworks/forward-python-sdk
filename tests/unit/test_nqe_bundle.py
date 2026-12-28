"""Merging a query and its imports into one self-contained source."""

from __future__ import annotations

import re

import pytest

from forward_sdk.nqe import NqeBundleError, bundle_sources
from forward_sdk.nqe.bundle import import_paths, module_path, tokenize

ENTRY = "/Lib/Main"


def bundle(**sources: str) -> str:
    """Bundle modules given as keyword arguments, ``Main`` being the entry."""
    return bundle_sources(ENTRY, {f"/Lib/{name}": text for name, text in sources.items()}).source


def body(source: str, module: str) -> str:
    """The rewritten text of one module within a bundle."""
    return source.split(f"// ---- module /Lib/{module}\n", 1)[1].split("// ---- module", 1)[0]


class TestPaths:
    def test_imports_are_absolute_library_paths(self) -> None:
        assert module_path("A/B") == "/A/B"
        assert module_path("/A/B") == "/A/B"
        assert module_path("@fwd/Lib") == "@fwd/Lib"

    def test_imports_are_read_in_order(self) -> None:
        source = 'import "A/One";\nimport "@fwd/Two";\nx = 1;'
        assert import_paths(source) == ("/A/One", "@fwd/Two")

    def test_an_import_inside_a_string_is_not_an_import(self) -> None:
        assert import_paths('x = "import \\"A\\";";') == ()


class TestNamespaces:
    def test_private_helpers_with_the_same_name_stay_distinct(self) -> None:
        """Two modules each keeping a private ``flatten`` is ordinary."""
        source = bundle(
            Helper="flatten(x) = x;\nexport helper(x) = flatten(x);",
            Main='import "Lib/Helper";\nflatten(x) = [x];\n@query\nmain() = helper(flatten(1));',
        )
        helper, main = body(source, "Helper"), body(source, "Main")
        helper_flatten = re.search(r"(\w+__flatten)\(x\) = x;", helper)
        main_flatten = re.search(r"(\w+__flatten)\(x\) = \[x\];", main)
        assert helper_flatten and main_flatten
        assert helper_flatten.group(1) != main_flatten.group(1)
        assert f"{main_flatten.group(1)}(1)" in main
        assert f"= {helper_flatten.group(1)}(x);" in helper

    def test_exports_resolve_through_the_importing_module(self) -> None:
        source = bundle(
            Helper="export answer = 42;",
            Main='import "Lib/Helper";\n@query\nmain() = answer;',
        )
        declared = re.search(r"export (\w+__answer) = 42;", source)
        assert declared
        assert f"main() = {declared.group(1)};" in source

    def test_a_module_does_not_see_its_imports_imports(self) -> None:
        """Only direct imports are visible, so a transitive name is left alone."""
        source = bundle(
            Deep="export deep = 1;",
            Mid='import "Lib/Deep";\nexport mid = deep;',
            Main='import "Lib/Mid";\n@query\nmain() = deep;',
        )
        assert body(source, "Main").rstrip().endswith("main() = deep;")

    def test_dependencies_come_first_and_the_query_last(self) -> None:
        result = bundle_sources(
            ENTRY,
            {
                "/Lib/Main": 'import "Lib/A";\n@query\nmain() = a;',
                "/Lib/A": 'import "Lib/B";\nexport a = b;',
                "/Lib/B": "export b = 1;",
            },
        )
        assert result.modules == ("/Lib/B", "/Lib/A", "/Lib/Main")
        assert result.source.count("@query") == 1
        assert result.source.rstrip().endswith("main() = " + result.renamed["/Lib/A"]["a"] + ";")
        assert "import" not in result.source

    def test_a_query_annotation_in_a_dependency_is_dropped(self) -> None:
        """Only one @query may exist, and the entry's is the one being run."""
        source = bundle(
            Helper="@query\nexport helper(x: Number) = x;",
            Main='import "Lib/Helper";\n@query\nmain() = helper(1);',
        )
        assert source.count("@query") == 1
        assert "@query" not in body(source, "Helper")


class TestWhatIsNotAReference:
    def test_parameters_shadow_top_level_names(self) -> None:
        source = bundle(Main="x = 1;\nf(x) = x + 1;\n@query\nmain() = f(x);")
        assert "f(x) = x + 1;" in re.sub(r"\w+__f\b", "f", source)
        assert re.search(r"\w+__f\(\w+__x\);", source)

    def test_local_bindings_shadow_until_their_expression_ends(self) -> None:
        source = bundle(Main=("x = 1;\n@query\nmain() = [foreach x in [2] select x, x];"))
        rewritten = body(source, "Main")
        assert "foreach x in [2] select x," in rewritten
        assert re.search(r"select x, \w+__x\]", rewritten), "the binding ends at the comma"

    def test_let_and_group_bindings(self) -> None:
        source = bundle(
            Main=(
                "k = 1;\nv = 2;\n"
                "@query\n"
                "main() = foreach r in [1] let k = r group r as v by k as g select { v: v, g: g };"
            )
        )
        rewritten = body(source, "Main")
        assert "let k = r group r as v by k as g select { v: v, g: g }" in rewritten

    def test_field_selectors_and_record_labels_are_names_not_references(self) -> None:
        source = bundle(Main="name = 1;\n@query\nmain() = { name: name, other: device.name };")
        assert re.search(r"\{ name: \w+__name, other: device\.name \}", source)

    def test_record_shorthand_keeps_its_field_name(self) -> None:
        """``{ name }`` means ``{ name: name }``; renaming it would rename the field."""
        source = bundle(Main="name = 1;\n@query\nmain() = { name, other: 2 };")
        assert re.search(r"\{ name: \w+__name, other: 2 \}", source)

    def test_sort_keys_name_columns(self) -> None:
        query = "foreach d in [1] select { Name: d } order by Name asc"
        source = bundle(Main=f"Name = 1;\n@query\nmain() = {query};")
        assert "order by Name asc" in source

    def test_when_tags_and_their_bindings(self) -> None:
        source = bundle(
            Main=("ok = 1;\nv = 2;\n@query\nmain() = when x is ok(v) -> v; otherwise -> ok;")
        )
        rewritten = body(source, "Main")
        assert "when x is ok(v) -> v; otherwise -> " in rewritten
        assert re.search(r"otherwise -> \w+__ok;", rewritten)

    def test_a_semicolon_between_when_cases_does_not_end_the_declaration(self) -> None:
        source = bundle(Main="f(x) = when x is a -> 1; b -> 2;\n@query\nmain() = f(1);")
        assert re.search(r"\w+__f\(x\) = when x is a -> 1; b -> 2;", source)

    def test_literals_and_comments_are_left_alone(self) -> None:
        source = bundle(
            Main=(
                "x = 1;\n"
                "// x in a line comment\n"
                "/* x in a block comment */\n"
                "@query\n"
                'main() = { a: "x \\" x", b: re`x[`]x`, c: `x {x:string}`, d: x };'
            )
        )
        rewritten = body(source, "Main")
        assert "// x in a line comment" in rewritten
        assert "/* x in a block comment */" in rewritten
        assert '"x \\" x"' in rewritten
        assert "re`x[`]x`" in rewritten
        assert "`x {x:string}`" in rewritten
        assert re.search(r"d: \w+__x \}", rewritten)

    def test_text_blocks_are_opaque(self) -> None:
        source = bundle(Main='x = 1;\nt = """\nx and "x"\n""";\n@query\nmain() = t;')
        assert '"""\nx and "x"\n"""' in source


class TestRefusals:
    def test_a_missing_module_names_its_importer(self) -> None:
        with pytest.raises(NqeBundleError, match=r"/Lib/Gone \(imported by /Lib/Main\)"):
            bundle(Main='import "Lib/Gone";\n@query\nmain() = 1;')

    def test_an_import_cycle(self) -> None:
        with pytest.raises(NqeBundleError, match="circular import"):
            bundle(
                Main='import "Lib/A";\n@query\nmain() = 1;',
                A='import "Lib/Main";\nexport a = 1;',
            )

    def test_module_attributes_cannot_be_merged(self) -> None:
        with pytest.raises(NqeBundleError, match="module attributes"):
            bundle(Main="@juniper(INDENTATION);\n@query\nmain() = 1;")

    def test_a_bare_query_expression(self) -> None:
        with pytest.raises(NqeBundleError, match="bare query expression"):
            bundle(Main="foreach d in network.devices select d")

    def test_an_unterminated_literal(self) -> None:
        with pytest.raises(NqeBundleError, match="unterminated string"):
            tokenize('x = "open')

    def test_an_entry_without_a_query(self) -> None:
        with pytest.raises(NqeBundleError, match="exactly one @query to run, found 0"):
            bundle(Main="export x = 1;")

    def test_an_entry_with_two_queries(self) -> None:
        """Only one @query may exist; the server would reject the bundle."""
        with pytest.raises(NqeBundleError, match="found 2"):
            bundle(Main="@query\na() = 1;\n@query\nb() = 2;")

    def test_a_name_declared_twice(self) -> None:
        with pytest.raises(NqeBundleError, match="declared twice"):
            bundle(Main="x = 1;\nx = 2;\n@query\nmain() = x;")


def main_of(main: str, **modules: str) -> str:
    """The entry module's rewritten text, with every ``mN__`` prefix shortened to ``M_``."""
    return re.sub(r"z*m\d+__", "M_", body(bundle(Main=main, **modules), "Main")).strip()


class TestWhereANameTakesEffect:
    """Forward's RefMapperWithLocalVars: each qualifier is read before it binds."""

    @pytest.mark.parametrize(
        ("query", "expected"),
        [
            (
                "foreach a in [1] let x = x + 1 select x",
                "foreach a in [1] let x = M_x + 1 select x",
            ),
            ("foreach x in x select x", "foreach x in M_x select x"),
            (
                "foreach a in [1] foreach x in f(x) where x > 0 select x",
                "foreach a in [1] foreach x in f(M_x) where x > 0 select x",
            ),
            (
                "foreach a in [1] group x as x by x as k select {k, x}",
                "foreach a in [1] group M_x as x by M_x as k select {k, x}",
            ),
            (
                "foreach a in [1] let group = a let x = group + x select x",
                "foreach a in [1] let group = a let x = group + M_x select x",
            ),
        ],
    )
    def test_a_binding_does_not_reach_its_own_expression(self, query: str, expected: str) -> None:
        out = main_of(f"x = [1];\n@query\nmain() = {query};")
        assert out.endswith(f"main() = {expected};")

    def test_a_semicolon_between_when_cases_keeps_the_foreach_name(self) -> None:
        out = main_of("x = 1;\n@query\nmain() = foreach x in [2] select when x is A -> x; B -> x;")
        assert out.endswith("foreach x in [2] select when x is A -> x; B -> x;")

    def test_a_when_binding_ends_with_its_case(self) -> None:
        out = main_of("x = 1;\ny = 2;\n@query\nmain() = when y is A(x) -> x; B -> x;")
        assert out.endswith("when M_y is A(x) -> x; B -> M_x;")

    def test_the_limit_does_not_see_the_query_names(self) -> None:
        out = main_of("x = 1;\n@query\nmain() = foreach x in [2] select x limit x;")
        assert out.endswith("foreach x in [2] select x limit M_x;")

    def test_types_are_not_references(self) -> None:
        out = main_of(
            "Foo = 1;\n@query\nmain() = {a: null : Foo, b: null : List<Foo>, c: f[Foo](Foo)};"
        )
        assert out.endswith("{a: null : Foo, b: null : List<Foo>, c: f[Foo](M_Foo)};")


class TestImportsForwardRefuses:
    HELPERS = {"A": "export y = 1;", "B": "export y = 2;"}

    def test_a_name_two_imports_export_is_ambiguous_when_used(self) -> None:
        with pytest.raises(NqeBundleError, match="ambiguous"):
            main_of('import "Lib/A";\nimport "Lib/B";\n@query\nmain() = y;', **self.HELPERS)

    @pytest.mark.parametrize(
        "rest",
        ["@query\nmain() = 3;", "y = 3;\n@query\nmain() = y;", "@query\nmain(y) = y;"],
    )
    def test_an_unused_or_shadowed_clash_is_accepted(self, rest: str) -> None:
        assert main_of(f'import "Lib/A";\nimport "Lib/B";\n{rest}', **self.HELPERS)

    def test_a_module_imported_twice_is_refused(self) -> None:
        with pytest.raises(NqeBundleError, match="duplicate import"):
            main_of('import "Lib/A";\nimport "/Lib/A";\n@query\nmain() = y;', A="export y = 1;")


class TestClausesAndCases:
    """Clause words after any operand, and where a ``when`` binding ends."""

    @pytest.mark.parametrize(
        ("query", "expected"),
        [
            (
                "foreach a in [1] let x = null : List<String> group a as v by x as k select {k}",
                "foreach a in [1] let x = null : List<String> group a as v by x as k select {k}",
            ),
            (
                "foreach x in [1] select null : List<String> limit x",
                "foreach x in [1] select null : List<String> limit M_x",
            ),
            (
                "foreach a in r let x = a.group group a as v by x as k select {k}",
                "foreach a in r let x = a.group group a as v by x as k select {k}",
            ),
            (
                "foreach group in r let x = group group x as v by x as k select {k}",
                "foreach group in r let x = group group x as v by x as k select {k}",
            ),
            ("foreach x in r select x.group limit x", "foreach x in r select x.group limit M_x"),
            (
                "foreach a in r select null : Integer < x",
                "foreach a in r select null : Integer < M_x",
            ),
            (
                "when a is A(x) -> when b is B(y) -> y; otherwise -> x",
                "when a is A(x) -> when b is B(y) -> y; otherwise -> x",
            ),
            (
                "foreach a in r let y = when a is B -> 0; A(x) -> x where y > x select y",
                "foreach a in r let y = when a is B -> 0; A(x) -> x where y > M_x select y",
            ),
            (
                "foreach a in r select when a is B -> 0; A(x) -> x limit x",
                "foreach a in r select when a is B -> 0; A(x) -> x limit M_x",
            ),
            ("if a then when a is A(x) -> x else x", "if a then when a is A(x) -> x else M_x"),
            (
                "when a is A(x) -> if x then x else x; B -> x",
                "when a is A(x) -> if x then x else x; B -> M_x",
            ),
            (
                "foreach a in r group when a is A(x) -> x as v by x as k select {k}",
                "foreach a in r group when a is A(x) -> x as v by M_x as k select {k}",
            ),
        ],
    )
    def test_scope(self, query: str, expected: str) -> None:
        out = main_of(f"x = 1;\na = 1;\nb = 1;\nr = 1;\n@query\nmain() = {query};")
        renamed = re.sub(r"M_([abr])\b", r"\1", out)
        assert renamed.endswith(f"main() = {expected};")
