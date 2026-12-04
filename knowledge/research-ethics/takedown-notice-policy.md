# Takedown / notice-and-correction policy pattern

Verified: 2026-12-03 (17 U.S.C. § 512 read on Cornell LII via Firecrawl; ERIC and OpenAlex correction routes; GDPR Art. 5(1)(d)). This is a design pattern for a course project, not legal advice, and it does not claim DMCA safe-harbour status for EDUINTEL.

## Why EDUINTEL needs one

- The site may display third-party abstract text and sentences. Authors and publishers own that copyright (see `copyright-licensing-abstracts-vs-metadata.md`).
- The site shows author names (personal data) and automated labels about named papers, which may be wrong.
- So three kinds of request must have a clear route:
  1. copyright,
  2. personal data and accuracy,
  3. misclassification.
- ACM 1.4 asks for "some avenue for redress of grievances". GDPR Art. 5(1)(d) expects inaccurate personal data to be "erased or rectified without delay".

## Reference model: the elements of a U.S. copyright notice

17 U.S.C. § 512(c)(3)(A) lists what an effective notification of claimed infringement must "substantially" include:

1. a physical or electronic signature of a person authorised to act for the owner;
2. identification of the copyrighted work;
3. identification of the material to be removed, with information sufficient to locate it;
4. contact information for the complaining party;
5. a statement of good-faith belief that the use is not authorised by the owner, its agent or the law;
6. a statement that the notice is accurate and, under penalty of perjury, that the sender is authorised to act.

The formal safe harbour also requires a designated agent registered with the U.S. Copyright Office. That is **not** assumed here. We borrow the *information checklist* so that requests are actionable. We do not require legal formality from requesters.

## Pattern for EDUINTEL

**1. Contact point.** One address or issue-tracker link, shown in the site footer, the About page and the README: "Copyright, privacy or correction requests". Do not collect text through a site form.

**2. Request content requested (not mandatory):**

- the URL or record ID on EDUINTEL;
- what is wrong (copyright / personal data / misclassification / other);
- the requester's relationship to the work (author, publisher, other);
- for copyright: the work and the passage;
- a contact for follow-up.

**3. Triage times (team commitments, to be agreed):**

- acknowledge within 5 working days;
- for copyright and personal-data requests, **disable display first and investigate second**: hide the abstract text or sentence while reviewing;
- decide within 15 working days.

**4. Actions available:**

- remove the abstract text but keep the CC0 metadata and link;
- remove a label or override it in `data/annotations/overrides.json`;
- correct the metadata;
- remove the record entirely, logged as `exclusion_reason = "takedown"`.

**5. Persistence.**

- Apply the change to the **next snapshot and build**. A takedown list in `data/metadata/takedowns.json` is checked by `pipeline/build.py`, so a re-pull cannot silently restore removed content.
- The list stores IDs and reasons, not personal details of the requester.

**6. Upstream referral.**

- Metadata errors are also reported upstream:
  - OpenAlex invites tickets via openalex.org/contact (its docs suggest this for, e.g., abstracts with trailing non-abstract text);
  - ERIC has a "Changing or Removing Records" FAQ section.
- Upstream fixes reach EDUINTEL only at the next snapshot.

**7. Transparency.** Keep a public changelog line per action ("2027-01-10: abstract text removed for record X at publisher request"), with no requester identity.

**8. Abuse and disputes.** If a request appears mistaken, for example a CC BY abstract, reply with the licence evidence. Keep the item hidden until the dispute is resolved.

## How this applies to EDUINTEL

- **Ethics agent:** owns the policy text, the contact and the changelog.
- **Pipeline engineer:** implements the takedown and override lists, fails the build if a listed ID appears in the output, and records the counts in `build_info`.
- **Dataset expert:** carries takedown IDs into each new snapshot's exclusion log, so the PRISMA-style counts include "removed on request".
- **Frontend:** adds the footer link, and a "Report a problem" link on each record card that pre-fills the record ID.

## Sources

- 17 U.S. Code § 512, Limitations on liability relating to material online (Cornell LII): https://www.law.cornell.edu/uscode/text/17/512 (Verified: 2026-12-03)
- GDPR Art. 5 (accuracy principle): https://gdpr-info.eu/art-5-gdpr/ (Verified: 2026-12-03)
- ACM Code of Ethics 1.4: https://www.acm.org/code-of-ethics (Verified: 2026-12-03)
- OpenAlex, Works attributes (contact for abstract problems): https://help.openalex.org/data/works/attributes/ (Verified: 2026-12-03)
- ERIC FAQ ("Changing or Removing Records" section heading): https://eric.ed.gov/?faq (Verified: 2026-12-03; section body not expanded in the fetched page)
