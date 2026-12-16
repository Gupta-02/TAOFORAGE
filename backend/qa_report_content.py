"""Inspect generated PDF pages and extracted content with the local QA toolchain."""
from io import BytesIO

from pypdf import PdfReader

from engine import Config, evaluate
from reporting import render_pdf


for version, simulation in [('Local simulation v1', True), ('Trusted scorer v1', False)]:
    config = Config(subnet='SN 01', version=version, scenario='Cached response',
                    quality=68, dataset='synthetic-eight/v1', seed=7)
    result = evaluate(config)
    snapshot = {
        'run': 12, 'config': config.model_dump(), 'result': result,
        'simulation': simulation, 'fix': None, 'replay': {'match': True},
        'generated_at': '2026-12-16T00:00:00+00:00',
        'provenance': {'mode': 'synthetic simulation' if simulation else 'controlled validator execution',
                       'engine_sha256': 'a'*64},
    }
    pdf = render_pdf(snapshot)
    assert pdf.startswith(b'%PDF-')
    reader = PdfReader(BytesIO(pdf))
    assert 1 <= len(reader.pages) <= 5
    pages = [page.extract_text() for page in reader.pages]
    assert all(len(page.strip()) > 80 for page in pages)
    text = '\n'.join(pages)
    for phrase in ('Executive summary','Observed impact','Miner comparison',
                   'Reproduce this result','Mitigation and verification',
                   'Version and chain provenance','Technical limitations',
                   'SN 01','Cached response','synthetic-eight/v1'):
        assert phrase in text, (version, phrase)
    assert ('Synthetic simulation' if simulation else 'Controlled validator execution') in text
    print(f'PASS {version}: {len(reader.pages)} readable PDF pages, {len(pdf)} bytes')
