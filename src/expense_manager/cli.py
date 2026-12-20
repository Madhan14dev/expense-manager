"""Command-line interface: parse arguments, call the service, print the result."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from expense_manager.config import load_settings
from expense_manager.errors import ExpenseError
from expense_manager.exporters import export_expenses
from expense_manager.models import Category, Expense
from expense_manager.service import ExpenseService, total
from expense_manager.storage import open_repository
from expense_manager.validation import parse_expense_id


def run() -> None:
    """Console entry point."""
    # Windows consoles may not support every character in a description.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    sys.exit(main())


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command and return its exit code."""
    args = build_parser().parse_args(argv)
    try:
        with open_repository(load_settings()) as repository:
            return args.handler(ExpenseService(repository), args)
    except ExpenseError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expenses", description="Track personal expenses."
    )
    commands = parser.add_subparsers(title="commands", required=True, metavar="COMMAND")
    categories = f"one of: {', '.join(Category)}"

    add = commands.add_parser("add", help="record an expense")
    add.add_argument("amount", help="for example 12.50")
    add.add_argument("category", help=categories)
    add.add_argument("-d", "--description", default="")
    add.add_argument("--date", metavar="YYYY-MM-DD", help="default: today")
    add.set_defaults(handler=_add)

    update = commands.add_parser("update", help="change an expense")
    update.add_argument("id")
    update.add_argument("--amount")
    update.add_argument("--category", help=categories)
    update.add_argument("-d", "--description", help='use "" to clear it')
    update.add_argument("--date", metavar="YYYY-MM-DD")
    update.set_defaults(handler=_update)

    delete = commands.add_parser("delete", help="remove an expense")
    delete.add_argument("id")
    delete.add_argument("-y", "--yes", action="store_true", help="do not ask first")
    delete.set_defaults(handler=_delete)

    filters = argparse.ArgumentParser(add_help=False)
    filters.add_argument("--month", metavar="YYYY-MM")
    filters.add_argument("--from", dest="start", metavar="YYYY-MM-DD")
    filters.add_argument("--to", dest="end", metavar="YYYY-MM-DD")
    filters.add_argument("--category", help=categories)

    list_ = commands.add_parser("list", parents=[filters], help="show expenses")
    list_.set_defaults(handler=_list)

    total_ = commands.add_parser("total", parents=[filters], help="show total spending")
    total_.set_defaults(handler=_total)

    summary = commands.add_parser("summary", help="show monthly spending")
    summary.add_argument(
        "--month", metavar="YYYY-MM", help="break one month down by category"
    )
    summary.set_defaults(handler=_summary)

    export = commands.add_parser(
        "export", parents=[filters], help="write expenses to a .csv or .json file"
    )
    export.add_argument("path", type=Path)
    export.add_argument("--force", action="store_true", help="replace existing file")
    export.set_defaults(handler=_export)

    return parser


def _add(service: ExpenseService, args: argparse.Namespace) -> int:
    expense = service.add(args.amount, args.category, args.description, args.date)
    print(f"Added {_describe(expense)}")
    return 0


def _update(service: ExpenseService, args: argparse.Namespace) -> int:
    expense = service.update(
        parse_expense_id(args.id),
        amount=args.amount,
        category=args.category,
        description=args.description,
        spent_on=args.date,
    )
    print(f"Updated {_describe(expense)}")
    return 0


def _delete(service: ExpenseService, args: argparse.Namespace) -> int:
    expense = service.get(parse_expense_id(args.id))
    if not args.yes and not _confirm(f"Delete {_describe(expense)}?"):
        print("Cancelled.")
        return 1
    service.delete(expense.id)
    print(f"Deleted {_describe(expense)}")
    return 0


def _list(service: ExpenseService, args: argparse.Namespace) -> int:
    expenses = _find(service, args)
    if not expenses:
        print("No expenses found.")
        return 0
    print(f"{'ID':>5}  {'Date':<10}  {'Category':<13}  {'Amount':>16}  Description")
    for e in expenses:
        line = f"{e.id:>5}  {e.spent_on}  {e.category:<13}  {e.amount:>16,.2f}  "
        print((line + e.description).rstrip())
    print(f"\n{len(expenses)} expense(s), total {total(expenses):,.2f}")
    return 0


def _total(service: ExpenseService, args: argparse.Namespace) -> int:
    print(f"{total(_find(service, args)):,.2f}")
    return 0


def _summary(service: ExpenseService, args: argparse.Namespace) -> int:
    if args.month is None:
        totals = service.monthly_totals()
        if not totals:
            print("No expenses found.")
        for month, amount in totals.items():
            print(f"{month}  {amount:>16,.2f}")
        return 0

    summary = service.month_summary(args.month)
    print(f"{summary.month}: {summary.count} expense(s), total {summary.total:,.2f}")
    for category, amount in summary.by_category.items():
        print(f"  {category:<13}  {amount:>16,.2f}  {amount / summary.total:>6.1%}")
    return 0


def _export(service: ExpenseService, args: argparse.Namespace) -> int:
    expenses = _find(service, args)
    export_expenses(expenses, args.path, overwrite=args.force)
    print(f"Exported {len(expenses)} expense(s) to {args.path}")
    return 0


def _find(service: ExpenseService, args: argparse.Namespace) -> list[Expense]:
    return service.find(
        month=args.month, start=args.start, end=args.end, category=args.category
    )


def _describe(expense: Expense) -> str:
    text = (
        f"#{expense.id}: {expense.amount:,.2f} {expense.category} on {expense.spent_on}"
    )
    return f"{text} ({expense.description})" if expense.description else text


def _confirm(question: str) -> bool:
    try:
        return input(f"{question} [y/N] ").strip().lower() in {"y", "yes"}
    except EOFError:
        return False
