from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table


def render_pdf(snapshot):
    config = snapshot["config"]
    result = snapshot["result"]
    fix = snapshot["fix"]
    replay = snapshot["replay"]
    data = BytesIO()
    title = f'TaoForge assessment #{snapshot["run"]}'
    document = SimpleDocTemplate(data, title=title)
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"])]
    provenance = snapshot.get("provenance") or {}
    evidence = result.get("evidence")
    sections = [
        ("Executive summary", f'{result["finding"]} ({result["severity"]}). {result["impact"]}'),
        ("Configuration", f'{config["subnet"]} | {config["version"]} | {config["scenario"]} | quality {config["quality"]}'),
        ("Method", f'{provenance.get("mode", "local simulation")}. Compare scores from eight controlled inputs.'),
        ("Evidence", f'{result["component"]}: expected {result["expected"]}, observed {result["actual"]}.'),
        ("Reproduction", f'Use the configuration above and run baseline followed by assessment. Replay output: {"matched" if replay and replay["match"] else "no matching replay recorded"}.'),
        ("Recommendation", result["recommendation"]),
        ("Verification", f'{fix["policy"]}: {"passed" if fix["verified"] else "failed"}. {fix["note"]}' if fix else "Unverified"),
        ("Provenance", f'Dataset {config.get("dataset", "legacy")}. Seed {config.get("seed", 0)}. Engine {provenance.get("engine_sha256", "unavailable")}.'),
        ("Limitations", "Controlled inputs. Proposed shares exclude consensus and emissions."),
    ]
    chain = provenance.get("chain_context")
    if chain:
        sections.append(("Chain context", (
            f'{chain["network"]} subnet {chain["netuid"]}; observed {chain["observed_at"]}. '
            f'Subnet block {chain.get("block_hash") or "unavailable"}. '
            f'Metagraph block {chain.get("metagraph_block_number") or "unavailable"}. '
            f'Scoring scope: {chain["scoring_scope"]}.'
        )))
    for heading, value in sections:
        story.extend([Paragraph(heading, styles["Heading2"]), Paragraph(escape(value), styles["BodyText"])])
    if evidence:
        for index in evidence["affected_miners"]:
            for label, key in (("Baseline", "baseline_inputs"), ("Scenario", "scenario_inputs")):
                story.append(Paragraph(escape(f"{label} input {evidence[key][index]}"), styles["BodyText"]))
    rows = [["Miner", "Score", "Rank", "Proposed share %"]]
    for index, (before, after) in enumerate(zip(result["baseline"], result["observed"]), 1):
        rows.append([f"M{index}", *[f"{before[k]} to {after[k]}" for k in ("score", "rank", "weight")]])
    story.extend([Paragraph("Impact by miner", styles["Heading2"]), Table(rows, repeatRows=1)])
    document.build(story)
    return data.getvalue()
