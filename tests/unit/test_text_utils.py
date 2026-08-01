from __future__ import annotations

from app.core.text_utils import (
    content_fingerprint,
    detect_language,
    jaccard,
    normalize_text,
    sanitize_html,
    shingle_set,
)


def test_sanitize_html_strips_all_markup():
    assert sanitize_html("<p>Hello <b>world</b></p>") == "Hello world"


def test_sanitize_html_drops_script_content():
    cleaned = sanitize_html("<script>alert('x')</script>text")
    assert "<script>" not in cleaned
    assert "text" in cleaned


def test_sanitize_html_handles_none():
    assert sanitize_html(None) == ""


def test_normalize_folds_arabic_indic_digits():
    assert normalize_text("١٢٣") == "123"


def test_normalize_folds_persian_digits():
    assert normalize_text("۴۵۶") == "456"


def test_normalize_folds_alef_variants():
    assert normalize_text("أحمد") == normalize_text("احمد")


def test_normalize_folds_farsi_yeh_and_keheh():
    assert normalize_text("کی") == normalize_text("كي")


def test_normalize_collapses_whitespace():
    assert normalize_text("  a\n\t b  ") == "a b"


def test_detect_language_arabic_script():
    assert detect_language("قصف مدفعي على المدينة") == "ar"


def test_detect_language_hebrew():
    assert detect_language("תקיפה אווירית") == "he"


def test_detect_language_cyrillic():
    assert detect_language("артиллерийский обстрел") == "ru"


def test_detect_language_defaults_to_english_for_latin():
    assert detect_language("artillery shelling reported") == "en"


def test_fingerprint_is_stable_across_formatting():
    assert content_fingerprint("Hello  World") == content_fingerprint("hello world")


def test_fingerprint_differs_for_different_content():
    assert content_fingerprint("alpha") != content_fingerprint("beta")


def test_shingles_detect_copied_text():
    original = "an explosion was reported near the industrial district early on tuesday morning"
    copied = "an explosion was reported near the industrial district early on tuesday evening"
    assert jaccard(shingle_set(original), shingle_set(copied)) > 0.5


def test_shingles_of_unrelated_text_do_not_overlap():
    a = shingle_set("naval vessel boarded in the gulf of aden by armed men")
    b = shingle_set("power outage affects three districts after substation failure")
    assert jaccard(a, b) == 0.0
