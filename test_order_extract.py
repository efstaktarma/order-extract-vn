import unittest
import order_extract as O


class T(unittest.TestCase):
    def test_money(self):
        for s, v in [("150k", 150000), ("1tr2", 1200000), ("2,5tr", 2500000), ("1.250.000đ", 1250000), ("350.000₫", 350000),
                     ("2 triệu", 2000000), ("12tr800", 12800000), ("2tr35", 2350000), ("99.000", 99000), ("abc", None)]:
            self.assertEqual(O.parse_money(s), v, s)

    def test_basic_order(self):
        o = O.parse_order("Chị Lan 0912 345 678 đặt 2 áo thun trắng size M 150k, 1 quần jean 350.000đ giao 25 Nguyễn Trãi, Q1, HCM")
        self.assertEqual(o["sdt"], "0912345678")
        self.assertEqual(o["khach"], "Chị Lan")
        self.assertEqual(o["dia_chi"], "25 Nguyễn Trãi, Q1, HCM")
        self.assertEqual(len(o["items"]), 2)
        self.assertEqual(o["items"][0]["mon"], "áo thun trắng size M")
        self.assertEqual((o["items"][0]["so_luong"], o["items"][0]["don_gia"], o["items"][0]["thanh_tien"]), (2, 150000, 300000))
        self.assertEqual(o["items"][1]["thanh_tien"], 350000)

    def test_plus84_and_note(self):
        o = O.parse_order("Anh Hùng +84 912.345.678 lấy 3 hộp trà 1tr2 ship về 12 Lê Lợi, Huế ghi chú: gọi trước khi giao")
        self.assertEqual(o["sdt"], "0912345678")
        self.assertEqual(o["items"][0]["thanh_tien"], 3 * 1200000)
        self.assertEqual(o["ghi_chu"], "gọi trước khi giao")
        self.assertEqual(o["dia_chi"], "12 Lê Lợi, Huế")

    def test_multiple_orders_and_unreadable(self):
        rows = O.to_rows("Em Mai 0987654321 mua 1 son 199k giao Hà Nội\nxin chào shop còn hàng không")
        self.assertEqual(rows[0]["don"], 1)
        self.assertEqual(rows[0]["thanh_tien"], 199000)
        self.assertEqual(rows[1]["don"], 2)
        self.assertIn("KHÔNG ĐỌC ĐƯỢC", rows[1]["ghi_chu"])

    def test_csv_header_and_rows(self):
        out = O.to_csv(O.to_rows("Cô Hà 0901234567 đặt 2 gói cà phê 85k giao Đà Lạt"))
        lines = out.strip().splitlines()
        self.assertTrue(lines[0].startswith("don,khach,sdt,mon"))
        self.assertIn("0901234567", lines[1])
        self.assertIn("170000", lines[1])

    def test_no_phone_no_crash(self):
        o = O.parse_order("2 áo 100k")
        self.assertEqual(o["sdt"], "")
        self.assertEqual(o["items"][0]["thanh_tien"], 200000)


class Regression(unittest.TestCase):
    """6 câu đặt hàng lộn xộn (messy.txt), kỳ vọng do Mây đọc tay."""
    EXPECT = [
        ("0933222111", [("hộp bánh", 2, 120000), ("hộp trà", 1, 1500000)], "45 Hai Bà Trưng Hà Nội"),
        ("0977888999", [("cái ốp lưng iphone 15", 3, 79000)], "10 Trần Phú Đà Nẵng"),
        ("0388123456", [("túi xách", 1, 2300000)], "Cần Thơ"),
        ("0911222333", [("chai nước mắm", 5, 45000)], "Biên Hòa"),
        ("0966000111", [("gạo ST25 (kg)", 10, 28000), ("chai dầu ăn", 2, 65000)], "ấp 3 xã Tân Phú"),
        ("0944555666", [("bộ ga giường", 1, 450000)], ""),
    ]

    def test_messy(self):
        with open("messy.txt", encoding="utf-8") as f:
            lines = f.read().splitlines()
        for line, (sdt, items, addr) in zip(lines, self.EXPECT):
            o = O.parse_order(line)
            self.assertEqual(o["sdt"], sdt, line)
            self.assertEqual([(i["mon"], i["so_luong"], i["don_gia"]) for i in o["items"]], items, line)
            self.assertEqual(o["dia_chi"], addr, line)


    def test_warnings_and_xlsx(self):
        import tempfile, os
        rows = O.to_rows("Cô Hà 0901234567 đặt 2 gói cà phê 85k giao Đà Lạt\nanh Nam đặt 1 áo 99k")
        O.add_warnings(rows)
        self.assertEqual(rows[0]["canh_bao"], "")
        self.assertIn("thiếu SĐT", rows[1]["canh_bao"]); self.assertIn("thiếu địa chỉ", rows[1]["canh_bao"])
        try:
            import openpyxl
        except ImportError:
            return
        path = os.path.join(tempfile.mkdtemp(), "d.xlsx")
        self.assertEqual(O.to_xlsx(rows, path), 1)
        ws = openpyxl.load_workbook(path).active
        self.assertEqual(ws.cell(1, 1).value, "don"); self.assertEqual(ws.cell(2, 7).value, 170000)


class MultiLine(unittest.TestCase):
    def test_multiline_order_grouped(self):
        rows = O.to_rows("Tên: Hoàng\nĐT 0903999888\n- 1 balo 480k\n- 3 bút bi 5k\nNhận tại: 7 Pasteur Q1")
        self.assertEqual({r["don"] for r in rows}, {1})
        self.assertEqual(sum(r["thanh_tien"] for r in rows), 495000)
        self.assertEqual(rows[0]["sdt"], "0903999888")

    def test_x_quantity_forms(self):
        o = O.parse_order("cho e 2x cafe 29k, bánh kem x2 - 320k, 0933888777 giao Q1")
        self.assertEqual(sum(i["thanh_tien"] for i in o["items"]), 2 * 29000 + 2 * 320000)


if __name__ == "__main__":
    unittest.main()
