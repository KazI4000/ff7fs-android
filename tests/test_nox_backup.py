import tempfile
import unittest
import zipfile
from pathlib import Path

from bootstrap.nox_backup import BackupError, NoxBackup, find_backup


class TestNoxBackupDiscovery(unittest.TestCase):
    def test_find_backup_nested_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nested = root / "ff7fs-nox.npbk" / "sub"
            nested.mkdir(parents=True)
            vmdk = nested / "nox-disk2.vmdk"
            vmdk.write_bytes(b"placeholder")
            self.assertEqual(find_backup(root), vmdk)

    def test_zip_wrapped_npbk_inspection(self):
        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "ff7fs-nox.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("inner/backup.npbk", b"not-a-vmdk")
            with self.assertRaises(BackupError) as ctx:
                NoxBackup(zpath)
            self.assertIn("No NoxPlayer virtual disk", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
