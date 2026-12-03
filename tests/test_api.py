import json as pyjson

from jsonref import load, loads, dump, dumps


class TestApi(object):
    def test_loads(self):
        json = """{"a": 1, "b": {"$ref": "#/a"}}"""
        assert loads(json) == {"a": 1, "b": 1}

    def test_loads_kwargs(self):
        json = """{"a": 5.5, "b": {"$ref": "#/a"}}"""
        loaded = loads(json, parse_float=lambda x: int(float(x)))
        assert loaded["a"] == loaded["b"] == 5

    def test_load(self, tmpdir):
        json = """{"a": 1, "b": {"$ref": "#/a"}}"""
        tmpdir.join("in.json").write(json)
        assert load(tmpdir.join("in.json")) == {"a": 1, "b": 1}

    def test_dumps(self):
        json = """[1, 2, {"$ref": "#/0"}, 3]"""
        loaded = loads(json)
        # The string version should load the reference
        assert str(loaded) == "[1, 2, 1, 3]"
        # Our dump function should write the original reference
        assert dumps(loaded) == json

    def test_dump(self, tmpdir):
        json = """[1, 2, {"$ref": "#/0"}, 3]"""
        loaded = loads(json)
        # The string version should load the reference
        assert str(loaded) == "[1, 2, 1, 3]"
        dump(loaded, tmpdir.join("out.json"))
        # Our dump function should write the original reference
        assert tmpdir.join("out.json").read() == json

    def test_dumps_indent(self):
        # References to strings and numbers go through json's pure-Python
        # encoder when indent is set.
        json = """{"a": "x", "b": {"$ref": "#/a"}, "c": 1.5, "d": {"$ref": "#/c"}}"""
        expected = pyjson.dumps(pyjson.loads(json), indent=4)
        assert dumps(loads(json), indent=4) == expected

    def test_dump_indent(self, tmpdir):
        json = """{"a": "x", "b": {"$ref": "#/a"}}"""
        dump(loads(json), tmpdir.join("out.json"), indent=4)
        expected = pyjson.dumps(pyjson.loads(json), indent=4)
        assert tmpdir.join("out.json").read() == expected

    def test_dumps_top_level_reference(self):
        loaded = loads("""{"a": "x", "b": {"$ref": "#/a"}}""")
        assert dumps(loaded["b"], indent=4) == pyjson.dumps({"$ref": "#/a"}, indent=4)

    def test_dumps_indent_recursive(self):
        json = """{"tree": {"items": {"$ref": "#/tree"}}, "root": {"$ref": "#/tree"}}"""
        expected = pyjson.dumps(pyjson.loads(json), indent=2)
        assert dumps(loads(json), indent=2) == expected


class TestCustomEncoder:
    def test_custom_default_receives_encoder_instance(self):
        import json

        class Value:
            pass

        class CustomEncoder(json.JSONEncoder):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.prefix = "encoded"

            def default(self, value):
                if isinstance(value, Value):
                    return self.prefix
                return super().default(value)

        assert dumps(Value(), cls=CustomEncoder) == '"encoded"'
        assert dumps({"value": Value()}, cls=CustomEncoder) == '{"value": "encoded"}'

    def test_custom_encoder_fallback_preserves_references(self):
        import json
        from io import StringIO

        class Value:
            pass

        class CustomEncoder(json.JSONEncoder):
            def default(self, value):
                if isinstance(value, Value):
                    return "encoded"
                return super().default(value)

        document = loads('{"original": 1, "reference": {"$ref": "#/original"}}')
        document["custom"] = Value()
        output = StringIO()
        dump(document, output, cls=CustomEncoder)
        assert json.loads(output.getvalue()) == {
            "original": 1,
            "reference": {"$ref": "#/original"},
            "custom": "encoded",
        }

    def test_standard_encoder_rejects_unsupported_values_normally(self):
        import pytest

        with pytest.raises(TypeError, match="not JSON serializable"):
            dumps(object())
