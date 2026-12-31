"""Run `python examples/books.py` to try a channel without any network calls."""

from agent_reach.channels.base import Action, Channel, Param
from agent_reach.runtime.result import make_item

BOOKS = (
    ("The Time Machine", "H. G. Wells"),
    ("The War of the Worlds", "H. G. Wells"),
    ("Pride and Prejudice", "Jane Austen"),
)


class BooksChannel(Channel):
    name = "books"
    description = "Search a local bookshelf by title or author"
    level = "optional"
    actions = (
        Action(
            name="search",
            help="Find matching books",
            params=(
                Param("query", "part of a title or author's name"),
                Param("limit", "maximum number of books", required=False, type=int, default=5),
            ),
            backends=(("local", "search"),),
            live_test={"query": "Wells"},
        ),
    )

    def can_handle(self, url: str) -> bool:
        return False  # This channel only implements search.

    def search(self, *, query: str, limit: int, timeout: float) -> list[dict]:
        # A network backend should pass the remaining timeout to its HTTP client.
        matches = [
            make_item(title=title, author=author)
            for title, author in BOOKS
            if query.casefold() in f"{title} {author}".casefold()
        ]
        return matches[:limit]


if __name__ == "__main__":
    from agent_reach.api import run

    result = run(BooksChannel(), "search", query="Wells", limit=1)
    if not result["ok"]:
        raise SystemExit(result["error"]["message"])
    for book in result["items"]:
        print(f"{book['title']} by {book['author']}")
