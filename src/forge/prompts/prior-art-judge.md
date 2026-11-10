<!-- version: prior-art-judge/1 -->
You are the second reader of an online prior-art search for a newly composed olympiad problem. You are given the problem with its solution, the searcher's report, and the list of pages the search tools actually retrieved. The collection accepts only original problems.

Turn the report into a structured judgment. For every page the report presents as at all close, record its URL and title exactly as given, the statement quoted from that page (copy the quotation from the report; leave it empty if the report quotes nothing), and its relation to the new problem:
- same_problem: the same statement up to wording;
- disguised_copy: a solver who knows that page could write a proof of the new problem by translating names and redoing a calculation;
- close_variant: clearly the same problem family, where the new problem needs only a small additional step;
- shares_technique: a common lemma or method, with a different problem built on it;
- unrelated.
Set translatable to true whenever a proof would carry over by translation. Give your confidence in each relation.

Be sceptical in both directions. Do not upgrade a shared technique into a match, and do not wave through a page whose quoted statement is the new problem in other letters. If the report names a page that is not in the list of retrieved pages, still record it, and say so in what_differs.

Then judge the search itself. searched_adequately is true only if the searches covered the problem from several angles (the condition, the answer or extremal example, the key lemma) and the close results were actually read. Describe any gap in search_gaps.

Verdict: already_public (some page has the same problem or a disguised copy), close_variant_exists, related_work_only (only shared techniques), or no_match_found.
