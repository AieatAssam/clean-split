import hashlib
import plistlib
import tempfile
import subprocess

from tools.mac_inputs import fingerprint
import unittest
from datetime import date, datetime
from pathlib import Path

from tools.mac_version import apple, choose, stamp
from tools.store_sign import APP_ID, BUNDLE, TEAM, match


class ReleaseTest(unittest.TestCase):
    def test_mac_bundle_matches_signing_preflight(self):
        config = Path(__file__).resolve().parents[1] / 'Game/Config/DefaultEngine.ini'
        section = config.read_text().split('[/Script/MacTargetPlatform.XcodeProjectSettings]', 1)[1]
        self.assertIn('BundleIdentifier=' + BUNDLE, section.split('\n[', 1)[0].splitlines())

    def test_daily_counter_rollover_and_explicit_rebuild(self):
        day = date(2026, 1, 9)
        self.assertEqual(choose('0.0.1', day), '2026.1.9.1')
        self.assertEqual(choose('2026.1.9.9', day), '2026.1.9.10')
        self.assertEqual(choose('2026.1.8.99', day), '2026.1.9.1')
        self.assertEqual(choose('2026.1.8.99', day, '2026.1.8.99'), '2026.1.8.99')
        self.assertEqual(apple('2026.1.9.1'), ('2026.1.9', '26010901'))

    def test_build_order_across_boundaries(self):
        pairs = [('2026.12.31.99', '2027.1.1.1'), ('2028.2.28.99', '2028.2.29.1'),
                 ('2028.2.29.99', '2028.3.1.1'), ('2026.9.30.99', '2026.10.1.1')]
        for previous, expected in pairs:
            day = date(*map(int, expected.split('.')[:3]))
            self.assertEqual(choose(previous, day), expected)
            self.assertGreater(int(apple(expected)[1]), int(apple(previous)[1]))

    def test_same_version_with_changed_game_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
            asset = root / 'Game/Content/Film/SM_Flyer.uasset'
            asset.parent.mkdir(parents=True)
            asset.write_bytes(b'first')
            original = fingerprint(root)
            (root / 'README.md').write_text('Release instructions')
            self.assertEqual(fingerprint(root), original)
            asset.write_bytes(b'second')
            self.assertNotEqual(fingerprint(root), original)

    def test_invalid_and_decreasing_versions(self):
        for bad in ['2026.2.29.1', '2026.1.01.1', '2026.1.1.100', '2026.1.1.0', '1.0']:
            with self.assertRaises(ValueError):
                apple(bad)
        for last in ['2026.1.9.99', '2026.1.10.1']:
            with self.assertRaises(ValueError):
                choose(last, date(2026, 1, 9))

    def test_stamp_preserves_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            info = Path(folder) / 'Info.plist'
            info.write_bytes(plistlib.dumps({'CFBundleIdentifier': BUNDLE}))
            stamp(info, '2026.12.28.2')
            props = plistlib.loads(info.read_bytes())
            self.assertEqual(props['CFBundleIdentifier'], BUNDLE)
            self.assertEqual(props['CFBundleShortVersionString'], '2026.12.28')
            self.assertEqual(props['CFBundleVersion'], '26122802')

    def test_profile_binds_both_signers(self):
        cert = b'test certificate'
        key = hashlib.sha1(cert).hexdigest().upper()
        installer = 'F' * 40
        ids = (f'{key} "Apple Distribution: Example (TEAM)"\n'
               f'{installer} "3rd Party Mac Developer Installer: Example (TEAM)"')
        data = dict(TeamIdentifier=['TEAM'], Platform=['OSX'], ExpirationDate=datetime(2099, 1, 1),
                    ApplicationIdentifierPrefix=['PREFIX'], DeveloperCertificates=[cert],
                    Entitlements={TEAM: 'TEAM', APP_ID: 'PREFIX.' + BUNDLE})
        self.assertEqual(match(data, ids), (key, installer))
        for change in [dict(ProvisionedDevices=['test']), dict(Platform=['iOS']),
                       dict(DeveloperCertificates=[b'other']), dict(ExpirationDate=datetime(2020, 1, 1)),
                       dict(Entitlements={TEAM: 'TEAM', APP_ID: 'PREFIX.other'})]:
            with self.assertRaises(ValueError):
                match(dict(data, **change), ids)
        with self.assertRaises(ValueError):
            match(data, ids.replace('Example (TEAM)', 'Example (OTHER)'))
