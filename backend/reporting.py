"""Render a persisted assessment snapshot as a readable technical PDF."""
from io import BytesIO
import json
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, KeepTogether


INK = colors.HexColor('#111827')
MUTED = colors.HexColor('#526078')
LINE = colors.HexColor('#DDE3EC')
PAPER = colors.HexColor('#F5F7FA')
RED = colors.HexColor('#E24649')
ORANGE = colors.HexColor('#F49A35')


def _text(value):
    return escape(str(value if value is not None else 'Not recorded'))


def _page(canvas, document):
    canvas.saveState()
    width, height = A4
    canvas.setFillColor(RED)
    canvas.roundRect(44, height-43, 13, 13, 3, stroke=0, fill=1)
    canvas.setFillColor(ORANGE)
    canvas.roundRect(51, height-43, 13, 13, 3, stroke=0, fill=1)
    canvas.setFillColor(INK)
    canvas.setFont('Helvetica-Bold', 10)
    canvas.drawString(73, height-40, 'TAOFORGE')
    canvas.setStrokeColor(LINE)
    canvas.line(44, height-53, width-44, height-53)
    canvas.line(44, 43, width-44, 43)
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(44, 29, 'Economic security assessment · controlled conditions')
    canvas.drawRightString(width-44, 29, f'Page {document.page}')
    canvas.restoreState()


def render_pdf(snapshot):
    """Only render stored observations; never infer chain or financial effects."""
    config = snapshot['config']
    result = snapshot['result']
    fix = snapshot.get('fix')
    replay = snapshot.get('replay')
    provenance = snapshot.get('provenance') or {}
    evidence = result.get('evidence') or {}
    baseline = result['baseline']
    observed = result['observed']
    affected = evidence.get('affected_miners') or [0]
    excess = evidence.get('excess') or []
    focus = affected[excess.index(max(excess))] if excess and len(excess)==len(affected) else affected[0]
    focus = min(max(int(focus), 0), len(baseline)-1)
    mode = 'Synthetic simulation' if snapshot.get('simulation', not bool(evidence)) else 'Controlled validator execution'
    severity = result.get('severity', 'Unclassified')
    title = f'TaoForge assessment #{snapshot["run"]}'
    data = BytesIO()
    document = SimpleDocTemplate(data, pagesize=A4, title=title, author='TaoForge',
                                 leftMargin=44, rightMargin=44, topMargin=73, bottomMargin=57)
    wide = A4[0]-88
    styles = {
        'eyebrow': ParagraphStyle('eyebrow',fontName='Helvetica-Bold',fontSize=8.5,
                                  leading=12,textColor=RED,spaceAfter=7),
        'title': ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=26,
                                leading=30,textColor=INK,spaceAfter=10),
        'subtitle': ParagraphStyle('subtitle',fontName='Helvetica',fontSize=11,
                                   leading=16,textColor=MUTED,spaceAfter=17),
        'heading': ParagraphStyle('heading',fontName='Helvetica-Bold',fontSize=13,
                                  leading=17,textColor=INK,spaceBefore=18,spaceAfter=8),
        'body': ParagraphStyle('body',fontName='Helvetica',fontSize=9.5,
                               leading=14.5,textColor=INK,spaceAfter=7),
        'small': ParagraphStyle('small',fontName='Helvetica',fontSize=8.2,
                                leading=12,textColor=MUTED,spaceAfter=4),
        'mono': ParagraphStyle('mono',fontName='Courier',fontSize=7.1,
                               leading=10,textColor=INK,wordWrap='CJK',spaceAfter=5),
        'table_head': ParagraphStyle('table_head',fontName='Helvetica-Bold',fontSize=7.4,
                                     leading=10,textColor=colors.white),
        'table': ParagraphStyle('table',fontName='Helvetica',fontSize=7.7,
                                leading=11,textColor=INK),
        'metric_label': ParagraphStyle('metric_label',fontName='Helvetica',fontSize=8,
                                       leading=11,textColor=MUTED),
        'metric_value': ParagraphStyle('metric_value',fontName='Helvetica-Bold',fontSize=16,
                                       leading=19,textColor=INK),
    }

    def paragraph(value, style='body'):
        return Paragraph(_text(value), styles[style])

    def section(heading, body):
        return KeepTogether([paragraph(heading, 'heading'), paragraph(body)])

    story = [
        paragraph('ASSESSMENT REPORT  /  PERSISTED SNAPSHOT', 'eyebrow'),
        paragraph(result.get('finding', 'Assessment result'), 'title'),
        paragraph(f'{mode}  ·  {_text(config.get("subnet"))}  ·  {_text(config.get("scenario"))}', 'subtitle'),
    ]
    summary = [
        [paragraph('ASSESSMENT', 'metric_label'), paragraph('SEVERITY', 'metric_label'), paragraph('REPORT STATUS', 'metric_label')],
        [paragraph(f'#{snapshot["run"]}', 'metric_value'), paragraph(severity, 'metric_value'),
         paragraph('Verified on fixture' if fix and fix.get('verified') else 'Unverified', 'metric_value')],
    ]
    card = Table(summary, colWidths=[wide/3]*3)
    card.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PAPER),
                              ('BOX',(0,0),(-1,-1),.7,LINE),
                              ('TOPPADDING',(0,0),(-1,0),14),('BOTTOMPADDING',(0,0),(-1,0),3),
                              ('TOPPADDING',(0,1),(-1,1),0),('BOTTOMPADDING',(0,1),(-1,1),14),
                              ('LEFTPADDING',(0,0),(-1,-1),14)]))
    story.extend([card,Spacer(1,11)])
    story.append(section('Executive summary',
                         f'{result.get("description", "") } {result.get("impact", "") }'))

    before, after = baseline[focus], observed[focus]
    delta = after['score']-before['score']
    metric_data = [
        [paragraph(f'MINER {focus+1:02} SCORE', 'metric_label'),paragraph('RANK CHANGE', 'metric_label'),paragraph('PROPOSED SHARE', 'metric_label')],
        [paragraph(f'{before["score"]} → {after["score"]}', 'metric_value'),
         paragraph(f'{before["rank"]} → {after["rank"]}', 'metric_value'),
         paragraph(f'{before["weight"]}% → {after["weight"]}%', 'metric_value')],
    ]
    metrics = Table(metric_data,colWidths=[wide/3]*3)
    metrics.setStyle(TableStyle([('LINEABOVE',(0,0),(-1,0),2,ORANGE),
                                 ('BACKGROUND',(0,0),(-1,-1),PAPER),
                                 ('TOPPADDING',(0,0),(-1,0),12),('BOTTOMPADDING',(0,0),(-1,0),3),
                                 ('TOPPADDING',(0,1),(-1,1),0),('BOTTOMPADDING',(0,1),(-1,1),12),
                                 ('LEFTPADDING',(0,0),(-1,-1),12)]))
    story.extend([paragraph('Observed impact', 'heading'),metrics,
                  paragraph(f'Score difference for miner {focus+1:02}: {delta:+}. Shares are proposed within this assessment only; they are not on-chain weights or emission estimates.','small')])

    story.append(section('Method and configuration',
                         f'Validator version: {config.get("version", "Unknown")}. '
                         f'Dataset: {config.get("dataset", "Legacy/unknown")}. '
                         f'Strategy: {config.get("scenario", "Unknown")}. '
                         f'Quality input: {config.get("quality", "Unknown")}. '
                         f'Random seed: {config.get("seed", 0)}. '
                         'Baseline and scenario scores are ranked in descending order with lower miner IDs resolving ties. Proposed shares normalize scores within this run.'))
    story.append(section('Observed evidence',
                         f'{result.get("component", "Scoring component")}: expected {result.get("expected", "Not recorded")}; '
                         f'observed {result.get("actual", "Not recorded")}. '
                         f'The measured policy excess is {result.get("delta", "Not recorded")}.'))

    table_rows = [[paragraph(label,'table_head') for label in
                   ('Miner','Score before','Score after','Rank before','Rank after','Share before','Share after')]]
    for index, (old, new) in enumerate(zip(baseline, observed), 1):
        table_rows.append([paragraph(value,'table') for value in
                           (f'M{index:02}',old['score'],new['score'],old['rank'],new['rank'],
                            f'{old["weight"]}%',f'{new["weight"]}%')])
    impact = Table(table_rows,colWidths=[45,75,75,69,69,wide-45-75-75-69-69-75,75],repeatRows=1)
    impact.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),INK),
                                ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PAPER]),
                                ('LINEBELOW',(0,-1),(-1,-1),.7,LINE),
                                ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
                                ('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    story.extend([paragraph('Miner comparison', 'heading'),impact])

    story.append(section('Reproduce this result',
                         f'In ForgeLab select {config.get("subnet", "the subnet")}, '
                         f'{config.get("version", "the validator version")}, '
                         f'{config.get("dataset", "the dataset")} and '
                         f'{config.get("scenario", "the strategy")}. Set miner 01 quality to '
                         f'{config.get("quality", "the recorded value")}; run baseline, then assessment. '
                         f'Replay status: {"all recorded outputs matched" if replay and replay.get("match") else "no matching replay recorded"}.'))
    story.append(section('Mitigation and verification',
                         f'{result.get("recommendation", "No recommendation recorded")} '
                         +(f'Candidate {fix.get("policy", "unknown")}: '
                           f'{"fixed under tested conditions" if fix.get("verified") else "still reproducible or unverified"}. '
                           f'{fix.get("note", "")}' if fix else 'No verification attempt is included in this snapshot.')))

    if evidence:
        story.append(paragraph('Controlled input provenance', 'heading'))
        for index in affected:
            if not isinstance(index,int) or index<0: continue
            story.append(paragraph(f'Miner {index+1:02} · baseline input', 'small'))
            baseline_inputs=evidence.get('baseline_inputs') or []
            scenario_inputs=evidence.get('scenario_inputs') or []
            if index<len(baseline_inputs):
                story.append(paragraph(json.dumps(baseline_inputs[index],sort_keys=True), 'mono'))
            story.append(paragraph(f'Miner {index+1:02} · scenario input', 'small'))
            if index<len(scenario_inputs):
                story.append(paragraph(json.dumps(scenario_inputs[index],sort_keys=True), 'mono'))
    story.append(paragraph('Version and chain provenance', 'heading'))
    story.append(paragraph(f'Engine fingerprint: {provenance.get("engine_sha256") or "Unavailable"}. '
                           f'Execution mode: {provenance.get("mode") or mode}. '
                           f'Report snapshot created: {snapshot.get("generated_at") or "Not recorded"}.','small'))
    chain = provenance.get('chain_context') or {}
    if chain:
        story.append(paragraph(f'Chain context: {chain.get("network", "Unknown")} subnet {chain.get("netuid", "Unknown")}; '
                               f'observed {chain.get("observed_at", "Unknown")}; '
                               f'block hash {chain.get("block_hash") or "Unavailable"}; '
                               f'metagraph block {chain.get("metagraph_block_number") or "Unavailable"}; '
                               f'scoring scope {chain.get("scoring_scope", "Unknown")}.','small'))
    story.append(section('Technical limitations',
                         'This report contains controlled local observations. Synthetic fixtures do not prove a live subnet vulnerability. '
                         'A controlled validator result applies only to the pinned implementation and recorded inputs. '
                         'Proposed shares exclude consensus, on-chain weight updates and emissions. '
                         'No financial loss is estimated. A successful mitigation applies only under the tested conditions.'))
    document.build(story,onFirstPage=_page,onLaterPages=_page)
    return data.getvalue()

def render_ticket_pdf(ticket):
    """Render only persisted, independently verified ticket data."""
    from reportlab.lib.pagesizes import landscape
    from reportlab.platypus import Table, TableStyle
    data=BytesIO(); document=SimpleDocTemplate(data,pagesize=(260*mm,105*mm),leftMargin=12*mm,rightMargin=12*mm,topMargin=10*mm,bottomMargin=10*mm,title=ticket['serial'],author='TaoForge')
    styles={'title':ParagraphStyle('ticket-title',fontName='Helvetica-Bold',fontSize=20,textColor=colors.HexColor('#24211c')),'body':ParagraphStyle('ticket-body',fontName='Courier',fontSize=8.5,leading=12,textColor=colors.HexColor('#24211c')),'stamp':ParagraphStyle('ticket-stamp',fontName='Helvetica-Bold',fontSize=16,textColor=colors.HexColor('#8d2929'))}
    d=ticket['data']; rows=[['TAOFORGE · VERIFIED TRANSACTION CERTIFICATE',ticket['serial']],['TRANSFER',f"{d.get('amount','')} {d.get('asset','TAO')}"],['NETWORK',d.get('network','test')],['FROM',d.get('from_address','')],['TO',d.get('to_address','')],['EXTRINSIC',d.get('extrinsic_hash','')],['BLOCK',str(d.get('block_number',''))],['STATUS','FINALIZED · DISPATCH SUCCESS']]
    table=Table([[Paragraph(str(a),styles['body']),Paragraph(str(b),styles['body'])] for a,b in rows],colWidths=[35*mm,190*mm])
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#f3ebdd')),('BOX',(0,0),(-1,-1),1.5,colors.HexColor('#a68a55')),('INNERGRID',(0,1),(-1,-1),.25,colors.HexColor('#d4c39d')),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    document.build([Paragraph('TAOFORGE',styles['title']),Spacer(1,4),table,Spacer(1,4),Paragraph('Independently verified from the persisted chain receipt. '+str(d.get('explorer','')),styles['body'])])
    return data.getvalue()
