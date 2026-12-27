"""Project titles. Every generated document takes its title from PROJECT_TITLE, so the title is switched here only.

The registered title stands until the guide approves a change (SRMIST title-change window: 6-13 January 2027).
TITLE_CHOICE is the one switch: "working" (proposed) or "registered".
"""

REGISTERED_TITLE = ("PicoPast: Satellite-Based Evaluation and Back-Extension of PACE Picophytoplankton Abundance "
                    "Estimates for the North Indian Ocean Using Explainable Machine Learning")
WORKING_TITLE = ("How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the "
                 "North Indian Ocean")

BATCH = "Batch B38, Panel 3"  # the title slide of the Review 0 deck says B34, every other file B38: the team checks (open_items.md)
TITLE_CHOICE = "working"  # pending the guide's decision; set to "registered" to switch every document back

PROJECT_TITLE = WORKING_TITLE if TITLE_CHOICE == "working" else REGISTERED_TITLE
TITLE_STATUS = ("working title, pending guide approval" if TITLE_CHOICE == "working"
                else "registered title")
