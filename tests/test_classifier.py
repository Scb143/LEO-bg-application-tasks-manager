import unittest

from leo_cleaner.process_classifier import ProcessClassifier


class TestProcessClassifier(unittest.TestCase):
    def test_caching_and_classification(self) -> None:
        clf = ProcessClassifier()
        v1 = clf.classify(9999, "notepad++.exe", r"C:\Program Files\Notepad++\notepad++.exe", r"PC\User")
        v2 = clf.classify(9999, "notepad++.exe", r"C:\Program Files\Notepad++\notepad++.exe", r"PC\User")
        self.assertIs(v1, v2)
        self.assertFalse(v1.is_protected)

        clf.clear_cache()
        v3 = clf.classify(9999, "notepad++.exe", r"C:\Program Files\Notepad++\notepad++.exe", r"PC\User")
        self.assertIsNot(v1, v3)
        self.assertFalse(v3.is_protected)


if __name__ == "__main__":
    unittest.main()
