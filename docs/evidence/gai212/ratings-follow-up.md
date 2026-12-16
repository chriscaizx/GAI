# Rating availability audit

Local run 443c58b4 was VERIFIED with seven research rows and zero numeric ratings. All seven cited evidence sets were classified as macro evidence. The UI reflected null values it received from the backend.

Earlier versions let researchers propose cautious directional views on proxy evidence. The committee repeatedly blocked those when the portfolio label suggested broader exposure than the evidence supported. Commit c97b02c made abstention expressible as null. Commit 309ecdd then required cited direct evidence for every numeric rating. The approved research directory is mostly US macro data. US Treasury yields are direct observations of US rates. They are contextual for a global government bond basket. A Treasury bill yield also does not measure the realized return of a cash investment. iFinD prices exist separately in the private portfolio data path and are unavailable for external model prompts.

From methodology 2.1.3, a private verified market result includes Market trend rating for eligible classes with six valid month-end returns. It compares compounded three- and six-month results of an equal-weight eligible ETF proxy basket. The label is market direction. Formal Committee ratings remain evidence-gated and still drive any active tilt. Old runs retain their original content. The new calculation occurs during verified delivery, after all portfolio and risk checks, and is omitted for demo and persisted studies. Cash has no trend rating because the modeled cash return is not a market series.

Kimi accepted the implementation task but the response hit its output cap. The locally implemented fallback passed 120 Python tests, including known return calculations, currency and exclusion handling, and withholding on invalid history. Vite production build passed with the existing chunk-size warning. The model request and incomplete receipt are retained under ../jobs.

Browser checks with a synthetic rated trend and an unrated fundamental view passed at 390 and 1440 pixels. The page displays both decisions, the two returns and the source. The formal score scale stays blank for that row.

A private integrated test using a synthetic investor profile reproduced a second defect. The reviewer assigned Cash Neutral without sufficient corroboration, and the whole research run paused at the assets stage after bounded retries. Unsupported numeric proposals are now withheld individually before committee review. The original proposed score and reason remain in rating quality metadata. Review still checks every narrative and cannot approve a substituted score. Five added regression cases cover valid and unsupported Neutral, out-of-scope signals and valid directional views. The total is 125 Python tests.

A delivery regression verifies that the trend does not change the formal score, disappears from non-private deliveries and is never issued when risk approval is missing. The total is 126 Python tests.
