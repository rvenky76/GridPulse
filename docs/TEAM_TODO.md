# GridPulse: team checklist before the Dec 27 deadline

Tick each box when done. Items marked **(blocks submission)** must be finished.

## A. Run the new code once (10 to 20 minutes)
- [ ] Close Kiro's terminals (or restart Kiro), then open your own PowerShell window.
- [ ] `cd C:\projects\GridPulse_AI_Mobile\GridPulse_3`
- [ ] `..\.venv\Scripts\python.exe run_checks.py --zip`
- [ ] Send `check_summary.txt` to Kiro so the Predict numbers can be added to the proposal and any failures fixed.
- [ ] Delete leftovers: `Remove-Item -Recurse -Force proposal\_browser_profile, proposal\_sections, proposal\_preview, data\csb` and the broken partial download `data\csb.zip`.

## B. Eligibility and honesty (blocks submission)
- [ ] With the Team Leader, confirm all project content was created for the Challenge after Aug 1, 2026 (including earlier GridPulse milestones). If not, settle eligibility before going further.
- [ ] Confirm the AI-assistance wording in References [9], [10] and Acknowledgements is accurate.

## C. People evidence (by Dec 25)
- [ ] Run the usability test in `docs/usability_test_kit.md` with 5 to 8 volunteers, with adult supervision and consent.
- [ ] Collect 5 reports per volunteer in their own words; label them; save as `data/volunteer_reports.csv`; run `python evaluate_ai.py`.
- [ ] Write down SUS scores, task success, the top two problems, and what you changed.

## D. Video (blocks submission)
- [ ] Try the app yourself first on a computer and, if possible, a phone. Note anything that looks broken.
- [ ] Record up to 4 minutes: the problem (311 evidence), a live report through all six stages including the 911 warning and a "not fixed" answer, the AI performance table, safety and limits, next steps.
- [ ] Upload with a public, password-free link. Check it in a private window while signed out.

## E. Proposal PDF (`proposal/proposal.html`, blocks submission)
- [ ] Title page: every student's name, school or homeschool and grade; Team Leader and school or group; video link.
- [ ] Fill every orange `[TEAM: ...]` item in your own words: summary reflection, team safety review, apps you searched, roles, what each person learned, challenges you actually handled, Team Leader support, how you checked AI output, research done, thanks.
- [ ] Add the missing URLs for references 1, 2, 3, 4, 6 and 8.
- [ ] Add usability and volunteer results to Learning Achievements (page 8) once you have them.
- [ ] Rebuild: `..\.venv\Scripts\python.exe proposal\build_pdf.py`. Check `proposal\pdf_check.txt` says 11 pages or fewer and under 30 MB.
- [ ] Open the PDF and read every page. Check no text is cut off, all text is 12 point or larger, and no `[TEAM` text remains.

## F. Submit (by Dec 27, early)
- [ ] Final PDF named clearly, for example `GridPulse_AI_<TeamName>.pdf`.
- [ ] Submit through the official portal before the deadline. Keep a copy of the confirmation.
