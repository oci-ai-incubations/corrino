# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import json
import logging
import os
import tempfile
import time
import unittest
from datetime import datetime
from unittest.case import skip

from django.test import TestCase

from api.exceptions import RecipeSchemaValidationError

from .utils_cmd import Cmd, CmdSource, CmdUtil, obj_dict
from .utils_file import FileUtil
from .utils_ip_addr import IpAddrUtil
from .utils_json import DictUtil, JsonUtil
from .utils_json_encoder import CustomJSONEncoder
from .utils_log import DedupeFilter
from .utils_perf import performance
from .utils_prompt import PromptUtil
from .utils_time import TimeUtil

logger = logging.getLogger("test")


@skip("skipping test case")
class UtilsTests(TestCase):
    """
    NOTE - these tests actually download the data to file.
    """

    pass


class IpAddrTest(TestCase):
    def test_ip_addr_ipv4_parsing(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        test_matrix = [
            ("10.0.0.0", "10.0.0.0"),
            ("https://10.0.0.0", "10.0.0.0"),
            ("http://10.0.0.0:1234", "10.0.0.0"),
            ("https://255.255.255.255:65535", "255.255.255.255"),
            ("https://256.1.2.3:80", None),  # invalid octet 256
            ("ftp://10.0.0.0", None),  # not ftp match
            ("10.0.0.0:999999", None),  # invalid port
        ]

        for original, expected in test_matrix:
            ip_addr = IpAddrUtil.extract_ipv4(original)
            self.assertEqual(ip_addr, expected)


class DedupeFilterTest(unittest.TestCase):
    def _rec(self, name="control", level=logging.ERROR, msg="hello %s", args=("world",)):
        return logging.LogRecord(
            name=name,
            level=level,
            pathname=__file__,
            lineno=1,
            msg=msg,
            args=args,
            exc_info=None,
        )

    def test_window_zero_passes_everything(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        f = DedupeFilter(window_seconds=0)
        for _ in range(5):
            self.assertTrue(f.filter(self._rec()))

    def test_window_suppresses_duplicates(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        f = DedupeFilter(window_seconds=60)
        self.assertTrue(f.filter(self._rec()))
        # second identical record within the window is suppressed
        self.assertFalse(f.filter(self._rec()))
        self.assertFalse(f.filter(self._rec()))

    def test_window_does_not_suppress_distinct(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        f = DedupeFilter(window_seconds=60)
        self.assertTrue(f.filter(self._rec(msg="same")))
        self.assertTrue(f.filter(self._rec(msg="different")))  # different message
        self.assertTrue(f.filter(self._rec(level=logging.WARNING, msg="same")))  # different level
        self.assertTrue(f.filter(self._rec(name="drf", msg="same")))  # different logger

    def test_window_keys_on_rendered_message(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        f = DedupeFilter(window_seconds=60)
        # same format string but different args render to different messages
        self.assertTrue(f.filter(self._rec(msg="entry %s", args=("a",))))
        self.assertTrue(f.filter(self._rec(msg="entry %s", args=("b",))))
        self.assertFalse(f.filter(self._rec(msg="entry %s", args=("a",))))

    def test_filter_returns_true_when_get_message_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        f = DedupeFilter(window_seconds=60)

        class BadRecord:
            name = "x"
            levelno = logging.ERROR

            def getMessage(self):  # noqa: N802 - LogRecord style
                raise RuntimeError("boom")

        # filter swallows the exception and returns True (fail-open)
        self.assertTrue(f.filter(BadRecord()))

    def test_filter_resets_after_window(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # very short window so we can re-emit without sleeping a long time
        f = DedupeFilter(window_seconds=0.01)
        self.assertTrue(f.filter(self._rec()))
        self.assertFalse(f.filter(self._rec()))
        time.sleep(0.05)
        # After the window has elapsed, an identical record passes again.
        self.assertTrue(f.filter(self._rec()))

    def test_filter_prunes_stale_entries_when_oversized(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # very short window plus more than 1024 distinct messages -> triggers
        # the prune branch that GCs stale entries.
        f = DedupeFilter(window_seconds=0.001)
        for i in range(1100):
            self.assertTrue(f.filter(self._rec(msg=f"unique-{i}")))
        # After exceeding 1024 entries, the cache should have been compacted
        # to roughly only the entries still within the window.
        self.assertLess(len(f._seen), 1100)


class PerformanceDecoratorTest(unittest.TestCase):
    def test_decorator_returns_wrapped_value(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        @performance("label", log_info=True)
        def add(a, b):
            return a + b

        self.assertEqual(add(2, 3), 5)

    def test_decorator_log_info_false_branch(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        @performance("label", log_info=False, emit_metric=False)
        def add(a, b):
            return a + b

        self.assertEqual(add(10, 20), 30)

    def test_decorator_propagates_exceptions(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        @performance("boom")
        def bad():
            raise ValueError("explode")

        with self.assertRaises(ValueError):
            bad()


class TimeUtilTest(unittest.TestCase):
    def test_get_now_timestamp_returns_float(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        ts = TimeUtil.get_now_timestamp()
        self.assertIsInstance(ts, float)
        # plausible epoch value (post-2000)
        self.assertGreater(ts, 946684800.0)

    def test_datetime_to_iso_replaces_utc_offset(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from datetime import UTC

        dt = datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC)
        out = TimeUtil.datetime_to_iso_format(dt)
        self.assertTrue(out.endswith("Z"))
        self.assertNotIn("+00:00", out)

    def test_datetime_to_iso_without_tz_unchanged(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        dt = datetime(2024, 1, 1, 12, 0, 0)
        out = TimeUtil.datetime_to_iso_format(dt)
        # no UTC offset; should not gain a Z
        self.assertNotIn("Z", out)

    def test_get_now_utc_returns_aware_datetime(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        now = TimeUtil.get_now_utc()
        self.assertIsNotNone(now.tzinfo)


class PromptUtilTest(unittest.TestCase):
    def test_simple_substitution(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        out = PromptUtil.make_content_substitutions_directly(
            "Hello {name}, you have {count} items",
            {"name": "Alice", "count": "3"},
        )
        self.assertIn("Alice", out)
        self.assertIn("3", out)

    def test_substitution_with_missing_key_leaves_literal(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        out = PromptUtil.make_content_substitutions_directly("Hello {missing} world", {})
        # missing key skipped -> the key itself remains in output
        self.assertIn("missing", out)
        self.assertIn("Hello", out)

    def test_substitution_with_dict_value_serializes_json(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        out = PromptUtil.make_content_substitutions_directly("Config: {cfg}", {"cfg": {"a": 1}})
        # dict -> JSON string
        self.assertIn('"a": 1', out)

    def test_substitution_with_list_value_serializes_json(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        out = PromptUtil.make_content_substitutions_directly("vals: {arr}", {"arr": [1, 2, 3]})
        self.assertIn("1", out)
        self.assertIn("2", out)
        self.assertIn("3", out)

    def test_substitution_collapses_linebreaks(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        out = PromptUtil.make_content_substitutions_directly(
            "line1\nline2\nline3",
            {},
        )
        # \n in the input is collapsed to spaces
        self.assertNotIn("\n", out)
        self.assertIn("line1", out)
        self.assertIn("line2", out)

    def test_substitution_skips_keys_with_spaces(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # Keys with spaces are skipped; they pass through untouched.
        out = PromptUtil.make_content_substitutions_directly(
            "this {bad key here} works",
            {"bad key here": "should not appear"},
        )
        self.assertIn("bad key here", out)
        self.assertNotIn("should not appear", out)


class FileUtilTest(unittest.TestCase):
    def setUp(self):
        # Reset the class-level cache between tests so order is not significant.
        FileUtil.cached_filepaths = None

    def tearDown(self):
        FileUtil.cached_filepaths = None

    def test_read_contents_returns_text(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("hello world")
            path = f.name
        try:
            text = FileUtil.read_contents(path)
            self.assertEqual(text, "hello world")
        finally:
            os.unlink(path)

    def test_list_files_in_directory_no_hidden(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        with tempfile.TemporaryDirectory() as tmp:
            open(os.path.join(tmp, "a.txt"), "w").close()
            open(os.path.join(tmp, ".hidden"), "w").close()
            files = FileUtil.list_files_in_directory(tmp)
            self.assertIn("a.txt", files)
            self.assertNotIn(".hidden", files)

    def test_list_files_in_directory_with_hidden_and_full_path(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        with tempfile.TemporaryDirectory() as tmp:
            open(os.path.join(tmp, "a.txt"), "w").close()
            open(os.path.join(tmp, ".hidden"), "w").close()
            files = FileUtil.list_files_in_directory(tmp, include_full_path=True, exclude_hidden_files=False)
            self.assertEqual(len(files), 2)
            for f in files:
                self.assertTrue(f.startswith(tmp))

    def test_get_config_filepath_uses_cache(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "thing.json")
            with open(target, "w") as f:
                f.write("{}")
            FileUtil.config_root_dir = tmp
            FileUtil.cached_filepaths = None
            try:
                path = FileUtil.get_config_filepath("thing.json")
                self.assertIsNotNone(path)
                self.assertTrue(path.endswith("thing.json"))
                # Second call: cache populated, still returns the same value.
                self.assertEqual(FileUtil.get_config_filepath("thing.json"), path)
                # Unknown file -> None.
                self.assertIsNone(FileUtil.get_config_filepath("nope.json"))
            finally:
                FileUtil.config_root_dir = "logic/json"

    def test_get_config_filepath_contents(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "thing.json"), "w") as f:
                f.write("payload")
            FileUtil.config_root_dir = tmp
            FileUtil.cached_filepaths = None
            try:
                self.assertEqual(FileUtil.get_config_filepath_contents("thing.json"), "payload")
            finally:
                FileUtil.config_root_dir = "logic/json"

    def test_get_matching_config_filepaths_filters_by_substring(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        with tempfile.TemporaryDirectory() as tmp:
            sub = os.path.join(tmp, "needle")
            os.makedirs(sub)
            open(os.path.join(sub, "a.json"), "w").close()
            open(os.path.join(tmp, "b.json"), "w").close()
            FileUtil.config_root_dir = tmp
            FileUtil.cached_filepaths = None
            try:
                matches = FileUtil.get_matching_config_filepaths("needle")
                self.assertIn("a.json", matches)
                self.assertNotIn("b.json", matches)
            finally:
                FileUtil.config_root_dir = "logic/json"


class CustomJSONEncoderTest(unittest.TestCase):
    def test_object_with_dict(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        class Thing:
            def __init__(self):
                self.x = 1
                self.y = "two"

        text = json.dumps(Thing(), cls=CustomJSONEncoder)
        self.assertIn('"x": 1', text)
        self.assertIn('"y": "two"', text)

    def test_object_without_dict_returns_empty_dict(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # set instances do not have __dict__ in the meaningful sense; the
        # encoder default is supposed to drop them to {}.
        text = json.dumps({1, 2, 3}, cls=CustomJSONEncoder)
        self.assertEqual(text, "{}")


class JsonUtilTest(unittest.TestCase):
    def test_dumps_and_loads_roundtrip(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        data = {"a": [1, 2, 3], "b": {"c": True}}
        text = JsonUtil.dumps(data)
        self.assertEqual(JsonUtil.loads(text), data)

    def test_loads_if_json_valid(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(JsonUtil.loads_if_json('{"a":1}'), {"a": 1})

    def test_loads_if_json_invalid_returns_none(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertIsNone(JsonUtil.loads_if_json("not json"))

    def test_stringify_escapes_quotes(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        out = JsonUtil.stringify('hello "world"')
        # should be a JSON string literal (starts/ends with double quote)
        self.assertTrue(out.startswith('"'))
        self.assertTrue(out.endswith('"'))

    def test_load_and_dump_to_file(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        data = {"a": 1}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            path = f.name
        try:
            JsonUtil.dump(data, path)
            loaded = JsonUtil.load_from_file(path)
            self.assertEqual(loaded, data)
        finally:
            os.unlink(path)

    def test_normalize_oci_response(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        class FakeOci:
            def __str__(self):
                return '{"shape": "VM.X"}'

        out = JsonUtil.normalize_oci_response(FakeOci())
        self.assertEqual(out, {"shape": "VM.X"})

    def test_validate_json_schema_pass(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        schema = {"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"]}
        # should not raise
        JsonUtil.validate_json_schema({"x": 1}, schema)

    def test_validate_json_schema_failure_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        schema = {"type": "object", "required": ["x"]}
        with self.assertRaises(RecipeSchemaValidationError):
            JsonUtil.validate_json_schema({}, schema)


class DictUtilTest(unittest.TestCase):
    def test_get_dictionary_value_top_level(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = {"a": 1, "b": 2}
        self.assertEqual(DictUtil.get_dictionary_value(d, "a"), 1)

    def test_get_dictionary_value_nested_dict(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = {"outer": {"inner": {"target": 42}}}
        self.assertEqual(DictUtil.get_dictionary_value(d, "target"), 42)

    def test_get_dictionary_value_in_list_of_dicts(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = {"items": [{"nope": 1}, {"target": "found"}]}
        self.assertEqual(DictUtil.get_dictionary_value(d, "target"), "found")

    def test_get_dictionary_value_missing(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = {"a": 1}
        self.assertIsNone(DictUtil.get_dictionary_value(d, "nope"))

    def test_set_dictionary_value_top_level(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = {"a": 1}
        old, new = DictUtil.set_dictionary_value(d, "a", 99)
        self.assertEqual(d["a"], 99)
        self.assertEqual(old, 1)
        self.assertEqual(new, 99)

    def test_set_dictionary_value_missing_returns_none(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = {"a": 1}
        # missing key, no nested matches -> returns None
        self.assertIsNone(DictUtil.set_dictionary_value(d, "nope", "x"))

    def test_get_dict_containing_value_top_level(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        d = {"x": "needle"}
        self.assertEqual(DictUtil.get_dict_containing_value(d, "needle"), d)

    def test_get_dict_containing_value_nested(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        target = {"x": "needle"}
        d = {"outer": {"inner": target}}
        found = DictUtil.get_dict_containing_value(d, "needle")
        self.assertEqual(found, target)

    def test_get_dict_containing_value_in_list(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        target = {"v": "needle"}
        d = {"items": [{"v": "miss"}, target]}
        self.assertEqual(DictUtil.get_dict_containing_value(d, "needle"), target)

    def test_get_dict_containing_value_missing_returns_none(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertIsNone(DictUtil.get_dict_containing_value({"a": 1}, "missing"))

    def test_merge_dictionaries_in_place(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        a = {"x": 1, "nested": {"a": 1}}
        b = {"y": 2, "nested": {"b": 2}}
        merged = DictUtil.merge_dictionaries(a, b)
        self.assertEqual(merged["x"], 1)
        self.assertEqual(merged["y"], 2)
        self.assertEqual(merged["nested"], {"a": 1, "b": 2})
        # in-place: a was mutated
        self.assertIs(merged, a)

    def test_merge_dictionaries_conflict_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # `merge_dictionaries` raises the base `Exception`. We assert for it
        # specifically to acknowledge the existing API surface.
        with self.assertRaises(Exception):  # noqa: B017
            DictUtil.merge_dictionaries({"x": 1}, {"x": 2})

    def test_merge_dictionaries_out_of_place(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        a = {"x": 1, "nested": {"a": 1}}
        b = {"y": 2, "nested": {"b": 2}, "x": 99}  # overwrites
        merged = DictUtil.merge_dictionaries_out_of_place(a, b)
        # a is untouched
        self.assertEqual(a, {"x": 1, "nested": {"a": 1}})
        self.assertEqual(merged["x"], 99)
        self.assertEqual(merged["y"], 2)
        self.assertEqual(merged["nested"], {"a": 1, "b": 2})


class CmdTest(unittest.TestCase):
    def test_kind_default_and_set_get_key(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        self.assertEqual(c.get_kind(), "unknown")
        c.set_key("abc")
        self.assertEqual(c.get_key(), "abc")

    def test_eq_same_data_equal(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        a = Cmd()
        b = Cmd()
        a.add_data("k", "v")
        b.add_data("k", "v")
        self.assertEqual(a, b)

    def test_eq_different_data_not_equal(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        a = Cmd()
        b = Cmd()
        a.add_data("k", "v")
        b.add_data("k", "z")
        self.assertNotEqual(a, b)

    def test_eq_with_non_cmd_returns_false(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertNotEqual(Cmd(), "string")

    def test_str_contains_classname(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertIn("Cmd", str(Cmd()))

    def test_get_dict(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        d = c.get_dict()
        self.assertIn("kind", d)

    def test_data_round_trip(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_data("k", 42)
        self.assertEqual(c.get_data("k"), 42)

    def test_get_data_required_missing_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        with self.assertRaises(RuntimeError):
            c.get_data("nope", required=True)

    def test_get_data_with_default(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        self.assertEqual(c.get_data("nope", default="d"), "d")

    def test_context_data(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_context_data("ctx", "k", "v")
        self.assertEqual(c.get_context_data("ctx", "k"), "v")

    def test_get_context_data_missing_context_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        with self.assertRaises(RuntimeError):
            c.get_context_data("missing-ctx", "k")

    def test_get_context_data_required_missing_data_raises(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_context_data("ctx", "k", "v")
        with self.assertRaises(RuntimeError):
            c.get_context_data("ctx", "nope", required=True)

    def test_del_data_returns_value(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_data("k", "v")
        self.assertEqual(c.del_data("k"), "v")
        self.assertIsNone(c.get_data("k"))

    def test_del_data_missing_returns_none(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertIsNone(Cmd().del_data("nope"))

    def test_get_bool_data_actual_bool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_data("k", True)
        self.assertIs(c.get_bool_data("k"), True)

    def test_get_bool_data_truthy_strings(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        for v in ("true", "1", "yes", "on", "TRUE", "Yes"):
            c.add_data("k", v)
            self.assertTrue(c.get_bool_data("k"))

    def test_get_bool_data_falsy_strings(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        for v in ("false", "0", "no", "off", "anything"):
            c.add_data("k", v)
            self.assertFalse(c.get_bool_data("k"))

    def test_support_lifecycle(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.declare_support()
        self.assertTrue(c.is_supported())

    def test_support_declared_false(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.declare_support(supported=False)
        self.assertFalse(c.is_supported())

    def test_success_and_error_logging(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        self.assertFalse(c.is_success())
        c.log_success("done")
        self.assertTrue(c.is_success())
        c.log_error("oops")
        self.assertTrue(c.is_error())

    def test_get_now_timestamp_classmethod(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        ts = Cmd.get_now_timestamp()
        # match "YYYY-MM-DD HH:MM:SS.ffffff"
        self.assertRegex(ts, r"^\d{4}-\d{2}-\d{2}")

    def test_add_log_aggregates_duplicates(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_log("hello")
        c.add_log("hello")
        c.add_log("hello")
        logs = c.get_logs()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["count"], 3)

    def test_add_log_second_to_last_match(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_log("A")
        c.add_log("B")
        # third call matches the second-to-last (A) -> A's count goes up
        c.add_log("A")
        logs = c.get_logs()
        self.assertEqual(len(logs), 2)
        # second-to-last entry incremented
        self.assertEqual(logs[-2].get("count"), 2)

    def test_add_log_no_aggregate_branch(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_log("X", aggregate_duplicates=False)
        c.add_log("X", aggregate_duplicates=False)
        self.assertEqual(len(c.get_logs()), 2)

    def test_add_log_with_area_and_focus(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_log("hello", area="A", focus="F")
        entry = c.get_logs()[0]
        self.assertEqual(entry["area"], "A")
        self.assertEqual(entry["focus"], "F")


class CmdUtilTest(unittest.TestCase):
    def test_to_command_round_trip(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = CmdUtil.to_command('{"kind":"thing","data":{"k":"v"}}')
        self.assertEqual(c.get_kind(), "thing")
        self.assertEqual(c.get_data("k"), "v")

    def test_to_json_emits_dict(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c = Cmd()
        c.add_data("k", "v")
        text = CmdUtil.to_json(c)
        decoded = json.loads(text)
        self.assertEqual(decoded["data"]["k"], "v")

    def test_obj_dict_function(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        class Holder:
            def __init__(self):
                self.x = 1

        self.assertEqual(obj_dict(Holder()), {"x": 1})


class CmdSourceTest(unittest.TestCase):
    def test_feed_with_file(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("line1\nline2\n")
            path = f.name
        try:
            source = CmdSource(file=path)
            collected = []
            source.feed(lambda line: collected.append(line.rstrip()))
            self.assertEqual(collected, ["line1", "line2"])
        finally:
            os.unlink(path)
