# TaoForge hackathon demo

## Track and problem

Enter Developer Tools & Infrastructure. TaoForge helps subnet teams verify
that a change to validator scoring preserves intended reward behavior. The
core workflow is controlled regression testing with replay and portable
evidence. Live chain metadata identifies the subnet context for the run.

## Submission checklist

- Register the team on the HackQuest event page. List the track, project name
  and short description.
- Make the repository and reproducible setup instructions accessible to judges.
- Disclose the pre-event baseline in the README and submission. Include dated
  commits, scope by milestone, and what was added during the event.
- Include a video or walkthrough with the original result, replay, candidate
  result and exported evidence.
- Include a short pitch deck or a written route to adoption. Start with subnet
  maintainers and validator developers running scoring changes in CI.
- Check the live organizer schedule. The current HackQuest rules show final
  submission on January 19, 2027 at 23:59 UTC+8 and the working prototype
  checkpoint on December 22. A live testnet NetUID is a Track 1 requirement.

Official event: https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon

## Seven days from December 15

| Day | Deliverable |
|---|---|
| 1 | Register the team, record pre-existing work and agree on the assessment-to-report demo with a subnet maintainer. |
| 2 | Capture a real public subnet snapshot with source, NetUID and block. Rehearse the explorer from a clean browser. |
| 3 | Build one authorized validator-specific adapter or use the bundled controlled implementation with explicit provenance. |
| 4 | Run baseline, paired observation, replay and mitigation. Save one machine-readable evidence bundle. |
| 5 | Exercise workspace authorization, provider failure, and worker restart. Record failures and measured recovery. |
| 6 | Have another developer run the README on a clean environment. Measure where setup and interpretation cost time. |
| 7 | Record the demo, assemble the short pitch and submit the working prototype checkpoint. |

## Demo guardrails

Show a public subnet, then a controlled assessment with paired inputs. Show
the exact score invariant that failed and the verified candidate preserving it.
Open PDF and JSON output, then show the CI entry point and tests. Keep Base
attestation optional in the demo. Explain which provider results were actually
returned and which observations came from the controlled fixture.

Use qa_trusted.py and qa_queue_restart.py for the browser workflows. Use
qa_wallet.cjs with a disposable test account to check the wallet picker.
Live wallet extensions and authenticated TaoStats require separate verification.
Public browsing and signed workspace entry are distinct. A listed subnet is
chain metadata and should not be claimed as a functional subnet integration.
