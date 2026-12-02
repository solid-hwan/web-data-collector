import codecs
from email.message import Message
import io
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from sionlab_web_collector import __version__
from sionlab_web_collector.core import CollectorError, HTTPAdapter, collect, load_records, parse_page, verify_job


URL = 'https://example.invalid/items'
CONFIG = {'start_url': URL, 'item_selector': 'article', 'unique_key': 'id',
          'fields': {'id': {'selector': 'b'}, 'amount': {'selector': 'i', 'normalize': 'decimal'},
                     'value': {'selector': 'em', 'normalize': 'json'}}}


class Page:
    def __init__(self, html):
        self.html = html

    def fetch(self, url):
        return self.html, url


def fetch_bytes(payload, content_type):
    response = io.BytesIO(payload)
    response.status = 200
    response.url = URL
    response.headers = Message()
    response.headers['Content-Type'] = content_type
    with patch('sionlab_web_collector.core.build_opener') as opener:
        opener.return_value.open.return_value = response
        html, _ = HTTPAdapter().fetch(URL)
        request = opener.return_value.open.call_args.args[0]
        return html, request.get_header('User-agent')


class InputIntegrityTests(unittest.TestCase):
    def test_http_charset_bom_header_meta_and_utf8(self):
        for data, content_type in [
            ('<p>한글</p>'.encode('utf-8'), 'text/html'),
            ('<p>한글</p>'.encode('cp949'), 'text/html; charset=euc-kr'),
            ('<meta charset="cp949"><p>한글</p>'.encode('cp949'), 'text/html'),
            ('<meta http-equiv="Content-Type" content="text/html; charset=euc-kr"><p>한글</p>'.encode('cp949'), 'text/html'),
            ('<meta charset="utf-8"><p>한글</p>'.encode('cp949'), 'text/html; charset=cp949'),
            (codecs.BOM_UTF8 + '<p>한글</p>'.encode(), 'text/html; charset=cp949'),
            ('<p>한글</p>'.encode('utf-16'), 'text/html'),
        ]:
            with self.subTest(content_type=content_type, sample=data[:20]):
                text, agent = fetch_bytes(data, content_type)
                self.assertIn('한글', text)
                self.assertEqual(agent, 'SIONLAB-Web-Collector/' + __version__)

    def test_unknown_codec_and_invalid_bytes_fail(self):
        for payload, header in [(b'<p>ok</p>', 'text/html; charset=bad-test-charset'),
                                (b'<p>\xff</p>', 'text/html; charset=utf-8'),
                                ('<p>한글</p>'.encode('cp949'), 'text/html')]:
            with self.subTest(header=header), self.assertRaises(CollectorError):
                fetch_bytes(payload, header)

    def test_whitespace_keys_and_number_formats(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'job.db'
            result = collect(path, CONFIG, adapter=Page(
                '<article><b> </b></article><article><b>\t</b></article>'
                '<article><b>valid</b><i>19,95</i></article>'))
            self.assertEqual((result['stored_count'], result['missing_key_count'], result['partial']), (1, 2, True))
            self.assertEqual(load_records(path)[0]['fields']['amount']['missing_reason'], 'normalization_failed')
            keys = {**CONFIG, 'fields': {'id': {'selector': 'b', 'normalize':'integer'}}}
            result = collect(Path(tmp)/'ints.db', keys, adapter=Page(
                ''.join('<article><b>'+v+'</b></article>' for v in ('1','1.0','1e0','1,2,3'))))
            self.assertEqual((result['stored_count'],result['duplicate_count'],result['missing_key_count']), (1,2,1))
        rows, _ = parse_page('<article><b>x</b><i>1,234.50</i></article>', URL, CONFIG)
        self.assertEqual(rows[0]['fields']['amount']['normalized'], '1234.50')

    def test_decimal_expansion_is_bounded_before_formatting(self):
        with patch('sionlab_web_collector.core.MAX_NUMERIC_CHARS', 10):
            for value in ('1e10', '1e-9', '12345678901'):
                html = '<article><b>id</b><i>'+value+'</i></article>'
                fields = parse_page(html, URL, CONFIG)[0][0]['fields']
                self.assertEqual(fields['amount'], {'raw':value, 'normalized':None, 'missing_reason':'number_too_long'})
            fields = parse_page('<article><b>id</b><i>1e9</i></article>', URL, CONFIG)[0][0]['fields']
            self.assertEqual(fields['amount']['normalized'], '1000000000')

    def test_json_rejects_nonfinite_numbers_and_float_overflow(self):
        for value in ('NaN', '{"x":-Infinity}', '[1e999]'):
            rows, _ = parse_page('<article><b>x</b><em>'+value+'</em></article>', URL, CONFIG)
            field = rows[0]['fields']['value']
            self.assertEqual((field['raw'], field['normalized'], field['missing_reason']),
                             (value, None, 'normalization_failed'))
            json.dumps(rows, allow_nan=False)

    def test_next_url_uses_normalized_scheme_host_port(self):
        config = {**CONFIG, 'next_selector': 'a'}
        def following(link):
            return parse_page('<a href="'+link+'">next</a>', URL, config)[1]
        self.assertEqual(following('https://EXAMPLE.invalid:443/2'), 'https://EXAMPLE.invalid:443/2')
        for link in ('http://example.invalid/2', 'https://example.invalid:444/2'):
            with self.subTest(link=link), self.assertRaisesRegex(CollectorError, 'cross_origin_next_url'):
                following(link)

    def test_uri_safe_verification_snapshot(self):
        with TemporaryDirectory() as tmp:
            job = Path(tmp)/'수집 #1?결과.sqlite'
            collect(job, CONFIG, adapter=Page('<article><b>A</b></article>'))
            result = verify_job(job, include_records=True)
            self.assertTrue(result['valid'])
            self.assertEqual(result['stored_count'], len(result['records']))
            self.assertEqual(result['records'], load_records(job))
            self.assertFalse((Path(tmp)/'수집 ').exists())

    def test_legacy_integer_key_in_pending_queue_requires_new_job(self):
        with TemporaryDirectory() as tmp:
            job = Path(tmp)/'old.sqlite'
            config = {**CONFIG, 'max_items':1,'fields':{'id':{'selector':'b','normalize':'integer'}}}
            collect(job, config, adapter=Page('<article><b>1</b></article><article><b>2.0</b></article>'))
            with sqlite3.connect(job) as db:
                db.execute("DELETE FROM meta WHERE key='normalization_version'")
                queue = json.loads(db.execute("SELECT value FROM meta WHERE key='pending'").fetchone()[0])
                queued = queue['rows'][0]
                queued['fields']['id']['normalized']='2.0'
                queued['identity']='["2.0"]'
                db.execute("UPDATE meta SET value=? WHERE key='pending'",(json.dumps(queue),))
            with self.assertRaisesRegex(CollectorError, 'legacy_normalization_requires_new_job'):
                collect(job, resume=True)
            self.assertEqual(verify_job(job)['pending_items'], 1)

    def test_compatible_legacy_job_resumes_and_preserves_records(self):
        with TemporaryDirectory() as tmp:
            job = Path(tmp)/'old.sqlite'
            collect(job, {**CONFIG, 'max_items':1}, adapter=Page('<article><b>A</b></article><article><b>B</b></article>'))
            with sqlite3.connect(job) as db:
                db.execute("DELETE FROM meta WHERE key='normalization_version'")
            result = collect(job, resume=True)
            self.assertEqual((result['status'], result['stored_count']), ('complete', 2))
