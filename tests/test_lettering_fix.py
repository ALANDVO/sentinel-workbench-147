"""Test the lettering bug fix (#96/#40).

Verifies that per-glyph path fetching preserves alignment between glyph ids,
positions, and paths, preventing zip() from silently dropping trailing clusters.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from lettering import _line_new, _line_old


class TestLetteringBugFix(unittest.TestCase):
    """Test that per-glyph path fetching preserves alignment with glyph ids."""

    def test_new_behavior_preserves_length(self):
        """_line_new always returns len(paths) == len(ids)."""
        text = "A B"
        ids = [10, 2, 20]  # 'A', space, 'B'

        new_ids, new_positions, new_paths = _line_new(text, ids)

        # Critical invariant: len(paths) must equal len(ids)
        self.assertEqual(
            len(new_paths), len(ids),
            f"Bug fix not applied: len(paths)={len(new_paths)} != len(ids)={len(ids)}",
        )
        # Critical invariant: len(ids) must equal len(positions)
        self.assertEqual(
            len(new_ids), len(new_positions),
            "ids and positions must have same length",
        )

    def test_old_behavior_may_be_shorter(self):
        """_line_old (batch getPaths) may return fewer paths than ids on macOS CFF fonts."""
        text = "A B"
        ids = [10, 2, 20]  # 'A', space, 'B'

        old_ids, old_positions, old_paths = _line_old(text, ids)

        # The old behavior can return fewer paths (simulating the macOS bug)
        # On macOS with CFF fonts, getPaths([10, 2, 20]) might return only 2 paths
        # (dropping glyph 2 = space)
        self.assertLessEqual(
            len(old_paths), len(ids),
            "Old batch getPaths should be <= len(ids); may be shorter on macOS",
        )
        # Demonstrate the misalignment: zip would drop the space glyph
        zipped = list(zip(old_ids, old_paths))
        self.assertEqual(
            len(zipped), len(old_paths),
            "zip truncates to the shorter list, dropping trailing clusters",
        )

    def test_fix_prevents_zip_truncation(self):
        """Verify that the fix prevents zip from silently dropping items."""

        text = "A B C D E"  # 9 chars with spaces
        ids = [1, 2, 3, 4, 5, 6, 7, 8, 9]  # 9 glyph ids

        new_ids, new_positions, new_paths = _line_new(text, ids)

        # zip with equal-length lists preserves ALL items
        zipped = list(zip(new_ids, new_positions, new_paths))
        self.assertEqual(
            len(zipped), len(ids),
            f"Fix failed: zip produced {len(zipped)} items instead of {len(ids)}",
        )

        # Each position should have a corresponding path
        for i, (gid, pos, path) in enumerate(zipped):
            self.assertEqual(gid, ids[i], f"Mismatch at index {i}")
            self.assertIsNotNone(path, f"Path at index {i} should not be None")


if __name__ == "__main__":
    unittest.main()
