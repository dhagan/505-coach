# Competitive evidence update
Primary vendor documentation reviewed:
- SAP https://docs.sapsailing.com/ — Apache 2.0 platform, GPS rankings, speed, maneuvers and bearings. Java/OSGi, MongoDB, GWT, RabbitMQ: useful reference, not a proposed stack.
- https://www.sapsailing.com/release_notes_admin.html — maneuver-based ML wind direction AND speed fallback trained on approximately 12 million maneuvers; deliberately low confidence relative to actual sensors. Investigate transferability to 505s; not proof GPS uniquely identifies wind speed.
- https://dev.sapsailing.com/sailingserver/webservices/api/v1/raceWindGetDoc.html — explicit wind source selection and export permissions. Adopt source provenance concept.
- https://outsail.pro/ — professional coach workflow, leader/selected boat benchmark, time and distance gaps, leg-level VMG/speed/angle, maneuver loss/duration/exit speed, synchronized video, GPX and instrument imports. Direct competitor; gap analysis is not unique.
- https://sailsix.com/ — GPS fleet tack-based wind inference, shift tracking, laylines, VMC, tack recovery, distance gauges and fixed-line start metrics. Direct competitor; GPS-only wind inference is not unique.
## Requirements impact
Add VMC-to-mark alongside wind-relative VMG, user-selectable comparison boat alongside official cohorts, explicit wind source/confidence, linked time/distance gap views. Investigate video synchronization as later optional feature. Test moving rabbit gate support; no evidence above establishes competitor support or absence. Differentiate through validated 505-specific workflow and evidence quality, not generic feature claims.
## Limitations
Vendor claims verified in public documentation, no hands-on tests or algorithm accuracy measurements. No final superiority claim. Further source-code review of SAP wind estimation and controlled one-race comparisons remain open.
