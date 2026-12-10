"""References to cite for data fetched from each UCDP resource."""

import re

ANNUAL_2026 = (
    "Davies, S., Pettersson, T. & Öberg, M. (2026). Organized violence 1989-2025, "
    "and violent political protests. Journal of Peace Research. doi:10.1093/jopres/xjag046"
)
CANDIDATE = (
    "Hegre, H. et al. (2020). Introducing the UCDP Candidate Events Dataset. Research & Politics."
)
DATASET_PAPERS = {
    "gedevents": "Sundberg, R. & Melander, E. (2013). Introducing the UCDP Georeferenced Event Dataset. Journal of Peace Research 50(4).",
    "organizedviolencecy": "Sundberg, R. & Melander, E. (2013). Introducing the UCDP Georeferenced Event Dataset. Journal of Peace Research 50(4).",
    "ucdpprioconflict": "Gleditsch, N. P. et al. (2002). Armed Conflict 1946-2001: A New Dataset. Journal of Peace Research 39(5).",
    "dyadic": "Harbom, L., Melander, E. & Wallensteen, P. (2008). Dyadic Dimensions of Armed Conflict, 1946-2007. Journal of Peace Research 45(5).",
    "onesided": "Eck, K. & Hultman, L. (2007). Violence Against Civilians in War. Journal of Peace Research 44(2).",
    "nonstate": "Sundberg, R., Eck, K. & Kreutz, J. (2012). Introducing the UCDP Non-State Conflict Dataset. Journal of Peace Research 49(2).",
    "battledeaths": None,  # the annual paper only
}
YEARLY_VERSION = re.compile(r"\d{2}\.1")  # e.g. "26.1"; candidate versions look like "26.0.10"


def cite(resource: str, version: str = "26.1") -> list[str]:
    """Return the references UCDP asks users to cite for ``resource`` at ``version``.

    Parameters
    ----------
    resource : str
        UCDP resource name, e.g. ``"gedevents"``.
    version : str
        Dataset version, e.g. ``"26.1"`` or a GED candidate version like ``"26.0.10"``.

    Returns
    -------
    list of str
        One reference per entry, most general first.

    Raises
    ------
    ValueError
        If the resource is unknown, or the version is a yearly release other than
        26.1 (only the 2026 references are bundled; see https://ucdp.uu.se/downloads/).
    """
    if resource not in DATASET_PAPERS:
        valid = ", ".join(sorted(DATASET_PAPERS))
        raise ValueError(f"Unknown resource {resource!r}. Valid resources: {valid}")

    if not YEARLY_VERSION.fullmatch(version):
        if resource != "gedevents":
            raise ValueError(f"Version {version!r} looks like a candidate release; only gedevents has those.")
        return [CANDIDATE]

    if version != "26.1":
        raise ValueError(
            f"No bundled references for version {version!r}. "
            "See https://ucdp.uu.se/downloads/ for that release."
        )

    references = [ANNUAL_2026]
    if DATASET_PAPERS[resource]:
        references.append(DATASET_PAPERS[resource])
    return references