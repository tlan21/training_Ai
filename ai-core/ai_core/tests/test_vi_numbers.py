import pytest

from ai_core.data.vi_numbers import read_number, verbalize


@pytest.mark.parametrize('digits, words', [
    ('0', 'KHÔNG'), ('5', 'NĂM'), ('10', 'MƯỜI'), ('15', 'MƯỜI LĂM'), ('14', 'MƯỜI BỐN'), ('21', 'HAI MƯƠI MỐT'),
    ('24', 'HAI MƯƠI TƯ'), ('25', 'HAI MƯƠI LĂM'), ('100', 'MỘT TRĂM'), ('105', 'MỘT TRĂM LINH NĂM'),
    ('1005', 'MỘT NGHÌN KHÔNG TRĂM LINH NĂM'), ('2021', 'HAI NGHÌN KHÔNG TRĂM HAI MƯƠI MỐT'), ('1000000', 'MỘT TRIỆU'),
    ('1200000', 'MỘT TRIỆU HAI TRĂM NGHÌN'), ('05', 'KHÔNG NĂM'),
])
def test_read_number(digits, words):
    assert read_number(digits) == words


@pytest.mark.parametrize('text, spoken', [
    ('TỶ SỐ LÚC NÀY LÀ 1-0', 'TỶ SỐ LÚC NÀY LÀ MỘT KHÔNG'),
    ('U23 VIỆT NAM', 'U HAI MƯƠI BA VIỆT NAM'),
    ('KIỂM SOÁT BÓNG 54%', 'KIỂM SOÁT BÓNG NĂM MƯƠI TƯ PHẦN TRĂM'),
    ('CAO 1,79 MÉT', 'CAO MỘT PHẨY BẢY MƯƠI CHÍN MÉT'),
    ('1.000.000 NGƯỜI', 'MỘT TRIỆU NGƯỜI'),
    ('ĐỨNG THỨ 4', 'ĐỨNG THỨ TƯ'),
    ('GIÁ $5', 'GIÁ NĂM ĐÔ LA'),
    ('NHIỆT ĐỘ 30°C', 'NHIỆT ĐỘ BA MƯƠI ĐỘ C'),
    ('RỘNG 50 KM² THÔI', 'RỘNG NĂM MƯƠI KM VUÔNG THÔI'),
    ('KHÔNG CÓ SỐ', 'KHÔNG CÓ SỐ'),
])
def test_verbalize(text, spoken):
    assert verbalize(text) == spoken
    assert not any(c.isdigit() for c in verbalize(text))
