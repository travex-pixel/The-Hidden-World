"""Apply explicit factory waivers to a specific beat or to a named package artifact."""


def evaluate(codes, where, waivers):
    outstanding = []
    applied = []
    for code in codes:
        matched = next(
            (w for w in waivers if w.get("code") == code and w.get("where") == where),
            None,
        )
        if matched is None:
            outstanding.append(f"{code} {where}")
        else:
            if not str(matched.get("reason", "")).strip():
                raise ValueError(f"Empty waiver reason for {code} {where}")
            applied.append(matched)
    return outstanding, applied
