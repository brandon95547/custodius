import unittest

from custodius import pack


def book(i, category, folders, size):
    return {
        "id": str(i),
        "path": f"{category}/{'/'.join(folders)}/{i}",
        "category": category,
        "folders": folders,
        "title": f"t{i:03d}",
        "size": size,
    }


class Pack(unittest.TestCase):
    def test_first_pass_fills_in_catalog_order(self):
        books = [book(i, "A", ["x"], 40) for i in range(5)] + [book(10 + i, "B", ["y"], 40) for i in range(3)]
        assigned, too_big = pack.pack(books, {}, room=100)
        self.assertEqual(too_big, [])
        self.assertEqual([assigned[str(i)] for i in range(5)], [1, 1, 2, 2, 3])
        self.assertEqual(max(assigned.values()), 4)

    def test_existing_discs_keep_their_books(self):
        books = [book(i, "A", ["x"], 40) for i in range(4)]
        assigned, _ = pack.pack(books, {}, room=100)
        books.append(book(99, "A", ["x"], 10))
        again, _ = pack.pack(books, {"assigned": assigned}, room=100)
        for i in range(4):
            self.assertEqual(again[str(i)], assigned[str(i)])
        self.assertIn(again["99"], (1, 2))  # joins a disc that holds its folder

    def test_new_book_without_room_opens_a_disc(self):
        books = [book(i, "A", ["x"], 50) for i in range(2)]
        assigned, _ = pack.pack(books, {}, room=100)
        books.append(book(9, "A", ["x"], 60))
        again, _ = pack.pack(books, {"assigned": assigned}, room=100)
        self.assertEqual(again["9"], 2)

    def test_file_bigger_than_a_disc_is_left_out(self):
        assigned, too_big = pack.pack([book(1, "A", [], 500)], {}, room=100)
        self.assertEqual(assigned, {})
        self.assertEqual([b["id"] for b in too_big], ["1"])

    def test_new_books_never_go_on_a_burned_disc(self):
        books = [book(i, "A", ["x"], 40) for i in range(3)]
        assigned, _ = pack.pack(books, {}, room=100)
        state = {"assigned": assigned, "burned": {"1": {}, "2": {}}}
        books += [book(98, "A", ["x"], 10), book(99, "B", ["y"], 10)]
        again, _ = pack.pack(books, state, room=100)
        self.assertEqual({i: again[i] for i in assigned}, assigned)
        self.assertEqual((again["98"], again["99"]), (3, 3))  # disc 2 has room, but it is closed
        self.assertEqual(pack.to_burn(books, again, state), [3])

    def test_new_books_fill_the_open_disc_until_it_is_burned(self):
        books = [book(1, "A", ["x"], 40), book(2, "A", ["x"], 10)]
        state = {"assigned": {"1": 1, "2": 2}, "burned": {"1": {}}}
        books.append(book(3, "A", ["x"], 10))
        state["assigned"], _ = pack.pack(books, state, room=100)
        self.assertEqual(state["assigned"]["3"], 2)
        state["burned"]["2"] = {}
        books.append(book(4, "A", ["x"], 10))
        again, _ = pack.pack(books, state, room=100)
        self.assertEqual(again["4"], 3)

    def test_moving_or_removing_a_book_leaves_a_burned_disc_burned(self):
        books = [book(1, "A", ["x"], 40), book(2, "A", ["x"], 40)]
        state = {"assigned": {"1": 1, "2": 1}, "burned": {"1": {}}}
        moved = {**books[0], "category": "B", "path": "B/x/1"}
        again, _ = pack.pack([moved], state, room=100)
        self.assertEqual(again, {"1": 1, "2": 1})  # the removed book is still on the disc
        self.assertEqual(pack.to_burn([moved], again, state), [])

    def test_a_burned_discs_number_is_not_used_again(self):
        state = {"assigned": {"1": 1}, "burned": {"1": {}}}
        again, _ = pack.pack([book(2, "A", ["x"], 10)], state, room=100)
        self.assertEqual(again["2"], 2)


class UniqueIds(unittest.TestCase):
    def test_identical_copies_get_their_own_ids(self):
        from custodius.scan import _unique_ids

        books = [
            {"id": "abc", "path": "A/1.pdf"},
            {"id": "abc", "path": "B/1.pdf"},
            {"id": "def", "path": "C/2.pdf"},
        ]
        _unique_ids(books)
        self.assertEqual(books[0]["id"], "abc")
        self.assertTrue(books[1]["id"].startswith("abc-"))
        self.assertEqual(books[1]["copy_of"], "abc")
        self.assertEqual(len({b["id"] for b in books}), 3)
        _unique_ids(books)  # a second scan gives the same ids
        self.assertTrue(books[1]["id"].startswith("abc-") and books[0]["id"] == "abc")
