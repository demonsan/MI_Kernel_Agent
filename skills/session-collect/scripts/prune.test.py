import hashlib
import unittest

from prune import build_plan, digest_json, execute_plan, safe_relative


def sha(data):
    return hashlib.sha256(data).hexdigest()


class PrunePolicyTests(unittest.TestCase):
    def setUp(self):
        self.base = 'logs/session-collect/C1/capture-a'
        self.raw = f'{self.base}/implementor/s1-aa-session.v4.jsonl.zstd'
        self.derived = f'{self.base}/implementor/s1.jsonl'
        self.bytes = {self.raw: b'compressed-original-prompt-and-log',
                      self.derived: b'{"parsed":"convenience view"}\n'}
        self.capture = {'checkpoint': 'C1', 'mode': 'explicit', 'capture_state': 'SNAPSHOT_READY',
                        'members': [{'role': 'implementor', 'session_id': 's1',
                                     'status': 'ok', 'live_capture': False,
                                     'unparsable_lines': 0, 'decompress': 'complete',
                                     'raw_output': 'implementor/s1-aa-session.v4.jsonl.zstd',
                                     'raw_sha256': sha(self.bytes[self.raw]),
                                     'raw_bytes': len(self.bytes[self.raw]),
                                     'output': 'implementor/s1.jsonl',
                                     'output_kind': 'derived-jsonl-not-byte-exact'}]}
        self.receipt = {'format': 1, 'checkpoint': 'C1', 'status': 'PROCESSED',
                        'collectorSessionId': 'collector-1',
                        'processedIterationIds': ['i1', 'i2'], 'referencesRepointed': True,
                        'captureManifest': {'sha256': 'a'*64}, 'corpusManifest': {'sha256': 'b'*64},
                        'entries': [{'kind': 'derived-jsonl', 'role': 'implementor',
                                     'session_id': 's1', 'path': self.derived,
                                     'bytes': len(self.bytes[self.derived]),
                                     'sha256': sha(self.bytes[self.derived])}]}
        self.lead = {'format': 1, 'checkpoint': 'C1', 'permission': 'PRUNE_DERIVED_ONLY',
                     'allTargetJobsTerminal': True, 'referencesRepointed': True,
                     'processedIterationIds': ['i1', 'i2'], 'implementorSessionIds': ['s1'],
                     'captureManifestSha256': 'a'*64, 'corpusManifestSha256': 'b'*64}
        self.policy = ('Derived log cleanup: APPROVED checkpoint=C1\n'
                       'Raw retention owner: Lead\nRaw backup location: private/archive\n')

    def lookup(self, path):
        data = self.bytes[path]
        return len(data), sha(data)

    def plan(self):
        return build_plan(self.receipt, self.capture, self.lead, self.lookup,
                          self.policy, capture_path=f'{self.base}/manifest.json', receipt_sha='c'*64)

    def test_only_derived_view_is_eligible_and_plan_is_stable(self):
        result = self.plan()
        self.assertEqual([x['path'] for x in result['files']], [self.derived])
        self.assertEqual(result['files'][0]['retainedRaw'], self.raw)
        self.assertEqual(result['reclaimBytes'], len(self.bytes[self.derived]))
        self.assertEqual(digest_json(result), digest_json(self.plan()))

    def test_live_missing_or_corrupt_raw_refuses(self):
        self.capture['members'][0]['live_capture'] = True
        with self.assertRaisesRegex(ValueError, 'live'):
            self.plan()
        self.capture['members'][0]['live_capture'] = False
        self.bytes[self.raw] = b'changed original'
        with self.assertRaisesRegex(ValueError, 'raw bytes'):
            self.plan()

    def test_changed_target_outside_path_and_unapproved_policy_refuse(self):
        self.bytes[self.derived] = b'writer changed intermediate'
        with self.assertRaisesRegex(ValueError, 'derived target changed'):
            self.plan()
        self.bytes[self.derived] = b'{"parsed":"convenience view"}\n'
        self.receipt['entries'][0]['path'] = 'raw/iterations/i1/prompt.txt'
        with self.assertRaisesRegex(ValueError, 'only the manifest'):
            self.plan()
        self.receipt['entries'][0]['path'] = self.derived
        self.policy = 'Derived log cleanup: NOT_APPROVED\n'
        with self.assertRaisesRegex(ValueError, 'approved run config'):
            self.plan()
        self.assertFalse(safe_relative('../outside.txt'))
        self.assertFalse(safe_relative('C:\\original-dsh-log'))

    def test_raw_or_ambiguous_capture_member_cannot_masquerade_as_derived(self):
        self.capture['members'][0]['output_kind'] = 'raw-original'
        with self.assertRaisesRegex(ValueError, "only the manifest"):
            self.plan()
        self.capture['members'][0]['output_kind'] = 'derived-jsonl-not-byte-exact'
        self.capture['members'].append(dict(self.capture['members'][0]))
        with self.assertRaisesRegex(ValueError, 'repeats a role/session'):
            self.plan()

    def test_other_member_live_does_not_block_settled_implementor(self):
        self.capture['capture_state'] = 'INCOMPLETE_PREFIX'
        self.capture['members'].append({'role': 'collector', 'session_id': 'collector-1',
                                        'status': 'ok', 'live_capture': True})
        self.assertEqual([item['sessionId'] for item in self.plan()['files']], ['s1'])

    def test_apply_sequence_never_unlinks_retained_original(self):
        events, removed = [], []
        def unlink(path):
            removed.append(path)
            del self.bytes[path]
        plan = self.plan()
        execute_plan(plan, digest_json(plan), self.lookup, unlink, events.append)
        self.assertEqual(removed, [self.derived])
        self.assertIn(self.raw, self.bytes)
        self.assertEqual([event['status'] for event in events],
                         ['STARTED', 'DELETING', 'DELETED', 'COMPLETE'])

    def test_failed_unlink_has_partial_audit_not_complete(self):
        events = []
        def denied(_path):
            raise PermissionError('sandbox refused deletion')
        plan = self.plan()
        with self.assertRaises(PermissionError):
            execute_plan(plan, digest_json(plan), self.lookup, denied, events.append)
        self.assertEqual([event['status'] for event in events], ['STARTED', 'DELETING'])
        self.assertIn(self.raw, self.bytes)
        self.assertIn(self.derived, self.bytes)

    def test_no_lead_ack_no_derived_cleanup(self):
        self.lead['allTargetJobsTerminal'] = False
        with self.assertRaisesRegex(ValueError, 'Lead ACK'):
            self.plan()
        self.lead['allTargetJobsTerminal'] = True
        self.lead['implementorSessionIds'] = ['other-role']
        with self.assertRaisesRegex(ValueError, 'Implementor session'):
            self.plan()


if __name__ == '__main__':
    unittest.main()
