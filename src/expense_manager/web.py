"""Web demo: the expense manager in a browser.

Run with ``streamlit run src/expense_manager/web.py``. Streamlit executes this file
from top to bottom on every interaction, so state lives in ``st.session_state``.

There is no login. Each visitor therefore gets a private in-memory repository filled
with sample data, and nothing is written to disk or shared between visitors.
"""

from collections import defaultdict
from collections.abc import Callable, Iterable
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

import altair as alt
import pandas as pd
import streamlit as st

from expense_manager.errors import ExpenseError
from expense_manager.exporters import export_expenses
from expense_manager.models import Category, Expense
from expense_manager.service import ExpenseService, total
from expense_manager.storage.memory import InMemoryExpenseRepository

ALL = "All"
CATEGORIES = [category.value for category in Category]
BAR_COLOR = "#2a78d6"

# (days ago, amount, category, description)
SAMPLE_EXPENSES = [
    (0, "12.50", "food", "Lunch"),
    (2, "64.20", "food", "Groceries"),
    (5, "45.00", "transport", "Train pass"),
    (9, "18.99", "entertainment", "Film streaming"),
    (14, "950.00", "housing", "Rent"),
    (20, "72.35", "utilities", "Electricity"),
    (27, "39.90", "shopping", "Headphones"),
    (33, "88.10", "food", "Groceries"),
    (38, "30.00", "health", "Pharmacy"),
    (44, "950.00", "housing", "Rent"),
    (51, "120.00", "education", "Python course"),
    (58, "45.00", "transport", "Train pass"),
    (66, "54.75", "food", "Dinner with friends"),
    (75, "950.00", "housing", "Rent"),
    (83, "68.40", "utilities", "Electricity"),
]


def main() -> None:
    st.set_page_config(page_title="Expense Manager", page_icon="💰", layout="wide")
    service = _session_service()

    st.title("Personal Expense Manager")
    st.caption(
        "Demo with sample data. Your changes are visible only to you and disappear "
        "when you reload the page."
    )
    if message := st.session_state.pop("message", None):
        st.toast(message)

    _add_form(service)

    month_column, category_column = st.columns(2)
    months = sorted(service.monthly_totals(), reverse=True)
    month = month_column.selectbox("Month", [ALL, *months])
    category = category_column.selectbox("Category", [ALL, *CATEGORIES])
    month_filter = None if month == ALL else month
    category_filter = None if category == ALL else category

    expenses = service.find(month=month_filter, category=category_filter)
    _metrics(expenses)
    _charts(
        by_month=service.find(category=category_filter),
        by_category=service.find(month=month_filter),
        month=month,
        category=category,
    )
    _table(service, expenses, month, category)


def _session_service() -> ExpenseService:
    """Return this visitor's service, creating it with sample data if needed."""
    if "service" not in st.session_state:
        service = ExpenseService(InMemoryExpenseRepository())
        for days_ago, amount, category, description in SAMPLE_EXPENSES:
            day = date.today() - timedelta(days=days_ago)
            service.add(amount, category, description, day.isoformat())
        st.session_state.service = service
        st.session_state.revision = 0
    return st.session_state.service


def _save(action: Callable[[], object], message: str) -> None:
    """Run a change, then redraw the page, or show why the change was refused."""
    try:
        action()
    except ExpenseError as error:
        st.error(str(error))
        return
    # Widget keys include the revision, so forms and selections reset after a change.
    st.session_state.revision += 1
    st.session_state.message = message
    st.rerun()


def _add_form(service: ExpenseService) -> None:
    revision = st.session_state.revision
    with st.sidebar:
        st.header("Add an expense")
        with st.form(f"add-{revision}"):
            amount = st.text_input("Amount", placeholder="12.50")
            category = st.selectbox("Category", CATEGORIES)
            description = st.text_input("Description", placeholder="Optional")
            spent_on = st.date_input("Date", date.today(), max_value=date.today())
            submitted = st.form_submit_button("Add expense", type="primary")
        if submitted:
            _save(
                lambda: service.add(
                    amount, category, description, spent_on.isoformat()
                ),
                "Expense added",
            )
        if st.button("Reset sample data"):
            del st.session_state.service
            st.rerun()


def _metrics(expenses: list[Expense]) -> None:
    amount = total(expenses)
    average = amount / len(expenses) if expenses else Decimal(0)
    columns = st.columns(3)
    columns[0].metric("Total spent", f"{amount:,.2f}")
    columns[1].metric("Expenses", len(expenses))
    columns[2].metric("Average expense", f"{average:,.2f}")


def _charts(
    by_month: list[Expense], by_category: list[Expense], month: str, category: str
) -> None:
    left, right = st.columns(2)
    with left:
        st.subheader("Spending by month")
        st.caption(f"Category: {category}")
        data = _totals(by_month, lambda e: e.spent_on.isoformat()[:7])
        _bar_chart(
            data,
            x=alt.X("group:O", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("amount:Q", title="Amount"),
            label="Month",
        )
    with right:
        st.subheader("Spending by category")
        st.caption(f"Month: {month}")
        data = _totals(by_category, lambda e: e.category.value)
        _bar_chart(
            data,
            x=alt.X("amount:Q", title="Amount"),
            y=alt.Y("group:N", title=None, sort="-x"),
            label="Category",
        )


def _totals(expenses: Iterable[Expense], key: Callable[[Expense], str]) -> pd.DataFrame:
    totals: defaultdict[str, Decimal] = defaultdict(Decimal)
    for expense in expenses:
        totals[key(expense)] += expense.amount
    # Charts need floats. The exact Decimal sums are already done at this point.
    rows = [(group, float(amount)) for group, amount in totals.items()]
    return pd.DataFrame(rows, columns=["group", "amount"])


def _bar_chart(data: pd.DataFrame, x: alt.X, y: alt.Y, label: str) -> None:
    if data.empty:
        st.info("No expenses to show.")
        return
    chart = (
        alt.Chart(data, height=280)
        .mark_bar(color=BAR_COLOR, size=20, cornerRadiusEnd=4)
        .encode(
            x=x,
            y=y,
            tooltip=[
                alt.Tooltip("group:N", title=label),
                alt.Tooltip("amount:Q", title="Amount", format=",.2f"),
            ],
        )
    )
    st.altair_chart(chart, width="stretch")


def _table(
    service: ExpenseService, expenses: list[Expense], month: str, category: str
) -> None:
    st.subheader("Expenses")
    if not expenses:
        st.info("No expenses match these filters.")
        return

    st.caption("Select a row to edit or delete it.")
    newest_first = expenses[::-1]
    selection = st.dataframe(
        [
            {
                "Date": expense.spent_on,
                "Category": expense.category.value,
                "Description": expense.description,
                "Amount": float(expense.amount),
            }
            for expense in newest_first
        ],
        column_config={"Amount": st.column_config.NumberColumn(format="%.2f")},
        hide_index=True,
        width="stretch",
        on_select="rerun",
        selection_mode="single-row",
        key=f"table-{st.session_state.revision}-{month}-{category}",
    ).selection.rows
    if selection:
        _edit_form(service, newest_first[selection[0]])

    st.download_button(
        "Download as CSV", _csv(expenses), file_name="expenses.csv", mime="text/csv"
    )


def _edit_form(service: ExpenseService, expense: Expense) -> None:
    with st.form(f"edit-{expense.id}-{st.session_state.revision}"):
        st.markdown(f"**Edit expense #{expense.id}**")
        columns = st.columns(4)
        amount = columns[0].text_input("Amount", f"{expense.amount:.2f}")
        category = columns[1].selectbox(
            "Category", CATEGORIES, CATEGORIES.index(expense.category)
        )
        description = columns[2].text_input("Description", expense.description)
        spent_on = columns[3].date_input(
            "Date", expense.spent_on, max_value=date.today()
        )
        save = st.form_submit_button("Save changes", type="primary")
        delete = st.form_submit_button("Delete expense")
    if save:
        _save(
            lambda: service.update(
                expense.id,
                amount=amount,
                category=category,
                description=description,
                spent_on=spent_on.isoformat(),
            ),
            "Expense updated",
        )
    if delete:
        _save(lambda: service.delete(expense.id), "Expense deleted")


def _csv(expenses: list[Expense]) -> bytes:
    """Reuse the file exporter, which also neutralizes spreadsheet formulas."""
    with TemporaryDirectory() as folder:
        path = Path(folder) / "expenses.csv"
        export_expenses(expenses, path)
        return path.read_bytes()


if __name__ == "__main__":
    main()
