"""Synthèse sur mesures historiques réelles, isolation des exports et responsive."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

identity = 'fd45e85a-0b14-4994-8625-ca84c6a1e637'
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))), headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1440, 'height':1000})
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto('http://127.0.0.1:3000', wait_until='domcontentloaded')
    page.get_by_text('opérationnel', exact=True).first.wait_for(timeout=90000)
    page.locator('aside').get_by_role('button', name='Évaluation scientifique', exact=True).click()
    page.get_by_role('button', name='Consulter l’historique des expériences', exact=True).click()
    page.get_by_label('Expérience enregistrée', exact=True).select_option(identity)
    summary = page.get_by_role('region', name='Synthèse scientifique de l’expérience', exact=True)
    table = summary.get_by_role('table', name='Mesures de l’expansion hiérarchique', exact=True)
    table.locator('tbody tr').first.wait_for(timeout=90000)
    measured = page.request.get('http://127.0.0.1:8000/api/v1/benchmarks/'+identity+'/summary').json()
    assert table.locator('tbody tr').count() == len(measured['hierarchical_effects']) == 6
    for row, data in zip(table.locator('tbody tr').all(), measured['hierarchical_effects']):
        assert row.locator('td').nth(2).text_content() == f"{data['coverage_difference']:.3f}"
        assert row.locator('td').nth(3).text_content() == 'Non mesuré'
    summary.get_by_text('Résultats par type de question', exact=True).click()
    assert summary.get_by_role('table', name='Résultats par type de question', exact=True).locator('tbody tr').count() == len(measured['by_question_type'])
    assert summary.get_by_role('table', name='Meilleurs scores observés', exact=True).locator('tbody tr').count() == len(measured['observed_leaders'])
    page.locator('aside').get_by_role('button', name='Comparaison', exact=True).click()
    page.get_by_label('Votre question en français').fill('Quel est l’objectif principal de Bank Al-Maghrib ?')
    page.get_by_role('button', name='Comparer les trois méthodes', exact=True).click()
    page.get_by_role('heading', name='Analyse des sources', exact=True).wait_for(timeout=120000)
    comparison_export = page.get_by_role('link', name='Exporter JSON', exact=True).get_attribute('href')
    assert identity not in comparison_export
    page.locator('aside').get_by_role('button', name='Évaluation scientifique', exact=True).click()
    assert identity in page.get_by_role('link', name='Exporter JSON', exact=True).get_attribute('href')
    summary.scroll_into_view_if_needed()
    page.screenshot(path='experiments/scientific-summary-desktop.png', full_page=False)
    for width in [768, 390]:
        page.set_viewport_size({'width':width, 'height':900})
        page.wait_for_function('document.documentElement.scrollWidth <= innerWidth')
    assert not errors, errors
    browser.close()
Path('experiments/browser-scientific-summary-check.json').write_text(json.dumps({'benchmark_id':identity, 'rows':6, 'matches_recorded_summary':True, 'missing_historical_timings_not_invented':True, 'comparison_and_benchmark_exports_isolated':True, 'responsive_widths':[768,390], 'page_errors':errors, 'gemini_real_call':False}, ensure_ascii=False, indent=2))
print('Synthèse réelle, effets hiérarchiques, exports indépendants et responsive vérifiés.')
