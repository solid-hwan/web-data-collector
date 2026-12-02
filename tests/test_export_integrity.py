"""작업 DB 보존, Excel 장문·자료형·오류 계약을 실제 임시 파일로 확인한다."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from openpyxl import load_workbook

from sionlab_web_collector.cli import main
from sionlab_web_collector.core import CollectorError, collect, load_records, verify_job
from sionlab_web_collector.exporting import OVERFLOW, export_job, export_rows, read_xlsx


class Source:
    def fetch(self, url):
        return '<article><h1>A</h1><i>1</i></article><article><h1>B</h1><i>2</i></article>', url


class ExportIntegrityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = {'start_url':'https://example.invalid/list', 'item_selector':'article', 'unique_key':'id',
                       'fields':{'id':{'selector':'h1'}, 'number':{'selector':'i','normalize':'json'}}}

    def run_cli(self, args):
        with contextlib.redirect_stdout(io.StringIO()) as stream:
            code = main(args)
        return code, json.loads(stream.getvalue())

    def test_input_and_link_aliases_remain_valid_databases(self):
        job = self.root / 'data.xlsx'
        collect(job, self.config, adapter=Source())
        hard = self.root / 'copy.jsonl'
        sym = self.root / 'linked.csv'
        os.link(job, hard)
        sym.symlink_to(job)
        for output in (job, hard, sym):
            code, data = self.run_cli(['export', '--job', str(job), '--output', str(output)])
            self.assertEqual((code, data['reason']), (2, 'export_would_overwrite_job'))
            self.assertTrue(verify_job(job)['valid'])
        self.assertFalse(sym.with_suffix('.csv.columns.json').exists())

    def test_csv_metadata_cannot_overwrite_source_or_another_output(self):
        job = self.root / 'out.csv.columns.json'
        collect(job, self.config, adapter=Source())
        target = self.root / 'out.csv'
        target.write_bytes(b'preserve')
        with self.assertRaisesRegex(CollectorError, 'export_would_overwrite_job'):
            export_job(job, target)
        self.assertEqual(target.read_bytes(), b'preserve')
        alias = self.root / 'other.csv'
        alias.write_bytes(b'separate')
        os.link(alias, alias.with_suffix('.csv.columns.json'))
        with self.assertRaisesRegex(CollectorError, 'export_outputs_overlap'):
            export_job(job, alias)
        self.assertEqual(alias.read_bytes(), b'separate')

    def test_job_uri_handles_reserved_path_characters(self):
        job = self.root / '자료#1?' / 'data.sqlite'
        collect(job, self.config, adapter=Source())
        output = self.root / 'sample.xlsx'
        export_job(job, output)
        code, data = self.run_cli(['verify', '--job', str(job), '--xlsx', str(output)])
        self.assertEqual((code, data['stored_count'], data['xlsx_matches']), (0, 2, True))
        self.assertFalse((self.root / '자료').exists())

    def test_different_json_types_do_not_compare_equal(self):
        job = self.root / 'work.sqlite'
        collect(job, self.config, adapter=Source())
        for replacement in (True, 1.0):
            rows = load_records(job)
            rows[0]['fields']['number']['normalized'] = replacement
            path = self.root / 'edited.xlsx'
            export_rows(rows, path)
            code, data = self.run_cli(['verify','--job',str(job),'--xlsx',str(path)])
            self.assertEqual((code, data['valid'], data['xlsx_matches']), (2, False, False))

    def test_verify_counts_and_comparison_rows_share_one_snapshot(self):
        self.config['max_items'] = 1
        job = self.root / 'progress.sqlite'
        collect(job, self.config, adapter=Source())
        initial = self.root / 'first-snapshot.xlsx'
        export_job(job, initial)

        def advance_and_read(path):
            collect(job, resume=True, adapter=Source())
            return read_xlsx(path)

        with patch('sionlab_web_collector.cli.read_xlsx', side_effect=advance_and_read):
            code, data = self.run_cli(['verify','--job',str(job),'--xlsx',str(initial)])
        self.assertEqual((code, data['stored_count'], data['xlsx_matches']), (0, 1, True))
        self.assertEqual(len(load_records(job)), 2)
        self.assertNotIn('records', data)

    def test_incomplete_xlsx_returns_a_json_error(self):
        job = self.root / 'work.sqlite'
        collect(job, self.config, adapter=Source())
        path = self.root / 'copy.xlsx'
        export_job(job, path)
        path.write_bytes(path.read_bytes()[:200])
        code, data = self.run_cli(['verify','--job',str(job),'--xlsx',str(path)])
        self.assertEqual((code, data['status'], data['reason']), (2, 'error', 'invalid_or_damaged_xlsx'))

    def test_long_collection_settings_roundtrip_in_both_modes(self):
        job = self.root / 'wide.sqlite'
        config = copy.deepcopy(self.config)
        for index in range(155):
            config['fields'][f'field-{index}'] = {'selector':'.list-entry-' + ('a' * 200)}
        collect(job, config, adapter=Source())
        for mode in ('normal', 'write-only'):
            path = self.root / (mode + '.xlsx')
            export_job(job, path, mode=mode)
            with contextlib.closing(load_workbook(path, read_only=True)) as book:
                meta = dict(book['Collection'].values)
                self.assertTrue(meta['query'].startswith(OVERFLOW))
                reference = meta['query'][len(OVERFLOW):]
                parts = sorted((int(n), chunk) for ref, n, chunk in list(book['_overflow'].values)[1:]
                               if ref == reference)
                self.assertEqual([n for n, _ in parts], list(range(len(parts))))
                self.assertEqual(json.loads(''.join(chunk for _, chunk in parts)), config)
            self.assertEqual(read_xlsx(path), load_records(job))
