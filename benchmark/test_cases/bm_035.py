def process_q1(revenue, expenses, headcount):
    gross = revenue - expenses
    margin = gross / revenue * 100
    cpe = expenses / headcount
    rpe = revenue / headcount
    ratio = revenue / expenses
    lines = []
    lines.append(f"Revenue: ${revenue:,.2f}")
    lines.append(f"Expenses: ${expenses:,.2f}")
    lines.append(f"Gross: ${gross:,.2f}")
    lines.append(f"Margin: {margin:.1f}%")
    lines.append(f"CPE: ${cpe:,.2f}")
    lines.append(f"RPE: ${rpe:,.2f}")
    lines.append(f"Ratio: {ratio:.2f}")
    if margin > 20:
        lines.append("EXCELLENT")
    elif margin > 10:
        lines.append("GOOD")
    elif margin > 0:
        lines.append("MARGINAL")
    else:
        lines.append("LOSS")
    return "\n".join(lines)


def process_q2(revenue, expenses, headcount):
    gross = revenue - expenses
    margin = gross / revenue * 100
    cpe = expenses / headcount
    rpe = revenue / headcount
    ratio = revenue / expenses
    lines = []
    lines.append(f"Revenue: ${revenue:,.2f}")
    lines.append(f"Expenses: ${expenses:,.2f}")
    lines.append(f"Gross: ${gross:,.2f}")
    lines.append(f"Margin: {margin:.1f}%")
    lines.append(f"CPE: ${cpe:,.2f}")
    lines.append(f"RPE: ${rpe:,.2f}")
    lines.append(f"Ratio: {ratio:.2f}")
    if margin > 20:
        lines.append("EXCELLENT")
    elif margin > 10:
        lines.append("GOOD")
    elif margin > 0:
        lines.append("MARGINAL")
    else:
        lines.append("LOSS")
    return "\n".join(lines)


def process_q3(revenue, expenses, headcount):
    gross = revenue - expenses
    margin = gross / revenue * 100
    cpe = expenses / headcount
    rpe = revenue / headcount
    ratio = revenue / expenses
    lines = []
    lines.append(f"Revenue: ${revenue:,.2f}")
    lines.append(f"Expenses: ${expenses:,.2f}")
    lines.append(f"Gross: ${gross:,.2f}")
    lines.append(f"Margin: {margin:.1f}%")
    lines.append(f"CPE: ${cpe:,.2f}")
    lines.append(f"RPE: ${rpe:,.2f}")
    lines.append(f"Ratio: {ratio:.2f}")
    if margin > 20:
        lines.append("EXCELLENT")
    elif margin > 10:
        lines.append("GOOD")
    elif margin > 0:
        lines.append("MARGINAL")
    else:
        lines.append("LOSS")
    return "\n".join(lines)


def process_q4(revenue, expenses, headcount):
    gross = revenue - expenses
    margin = gross / revenue * 100
    cpe = expenses / headcount
    rpe = revenue / headcount
    ratio = revenue / expenses
    lines = []
    lines.append(f"Revenue: ${revenue:,.2f}")
    lines.append(f"Expenses: ${expenses:,.2f}")
    lines.append(f"Gross: ${gross:,.2f}")
    lines.append(f"Margin: {margin:.1f}%")
    lines.append(f"CPE: ${cpe:,.2f}")
    lines.append(f"RPE: ${rpe:,.2f}")
    lines.append(f"Ratio: {ratio:.2f}")
    if margin > 20:
        lines.append("EXCELLENT")
    elif margin > 10:
        lines.append("GOOD")
    elif margin > 0:
        lines.append("MARGINAL")
    else:
        lines.append("LOSS")
    return "\n".join(lines)
