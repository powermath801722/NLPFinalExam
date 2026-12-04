// Privacy notice (text from docs/privacy.md section 2) and not-found view.
import { h, link, external, note } from "../dom.js";
import { ISSUES_URL } from "../labels.js";

export function notFound(route) {
  return h("div", { class: "view" }, h("h1", {}, "Page not found"),
    note("This address does not match any section of EDUINTEL."),
    h("p", {}, link("#/", "Go to the Executive Research Dashboard"), " or ", link("#/explorer", "open the Research Explorer"), "."));
}

export function privacy(ctx) {
  const snap = ctx.buildInfo?.provenance.snapshot_date;
  return h("div", { class: "view prose" },
    h("h1", {}, "Privacy notice"),
    note("Text version 2026-12-04, written by the Ethics role and re-checked in the Phase 10 review. Statements about headers and browser tests are checked by the test suite, not by this page."),
    h("p", {}, h("strong", {}, "What EDUINTEL is. "), "EDUINTEL is a descriptive map of published research on AI in education. It is a course project. It does not test whether AI interventions work."),
    h("p", {}, h("strong", {}, "Text you paste into “Analyze Your Own Research”. "),
      "Your text is processed in your browser and is never sent to us or to anyone else. The analysis runs on your device, in a background browser worker. We have no server that could receive it. The page does not store your text. To use the page your browser downloads program files and language data from this site and from the jsDelivr content network (Pyodide). Those downloads do not include your text."),
    h("p", {}, h("strong", {}, "No analytics, no cookies. "), "EDUINTEL uses no analytics, advertising, tracking scripts, third-party fonts or cookies."),
    h("p", {}, h("strong", {}, "What the hosts can see. "), "Like any website, the site's host (Netlify) and the content network that serves Pyodide (jsDelivr) receive standard technical request data such as your IP address and browser type when your browser loads a file. We do not receive or use that data. Their own policies apply: see ", external("https://www.netlify.com/privacy/", "Netlify's privacy policy"), " and the privacy policy published on jsDelivr's website."),
    h("p", {}, h("strong", {}, "People in the research records. "), "The records come from OpenAlex and ERIC and describe published works. Author names are personal data. We show them only inside a work's citation. We do not build author profiles, rankings, “most prolific” lists or person-level scores. Searching by author name returns the matching works only, as a library catalogue does. Institution and country counts describe records “as reported in affiliations” and are never shown as a ranked list. We do not extract or index the names of people mentioned inside abstracts. We do not try to identify the study participants, students, teachers or schools that research records describe."),
    h("p", {}, h("strong", {}, "Why we hold this data. "), "To produce a scholarly, descriptive map of published literature. We keep only what the citations and counts need."),
    h("p", {}, h("strong", {}, "Corrections and removal. "), "If something about you or your work is wrong, or you want an abstract excerpt or a record removed, open an issue at ",
      external(ISSUES_URL, ISSUES_URL), " with the label ", h("code", {}, "privacy"), ", ", h("code", {}, "takedown"), " or ", h("code", {}, "correction"),
      ". Please do not post sensitive details: give the record id and say what is wrong. We aim to hide disputed text first and decide within 15 working days (a team target, not a guarantee)."),
    snap ? h("p", { class: "caption" }, `Data snapshot ${snap}.`) : null);
}
