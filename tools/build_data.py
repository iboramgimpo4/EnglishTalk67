#!/usr/bin/env python3
"""90토픽 데이터를 만든다.

- pilot_spec.json  → 1·2번 토픽의 30문장(정답 문장·이미지·강조 단어)
- 아래 TOPICS     → 90개 토픽의 번호·제목·이모지·분류

출력:
  data/topics.json   (다른 프로그램이 읽는 원본 JSON)
  data/pilot_data.js (브라우저가 file:// 에서도 읽을 수 있는 window.CONV_DATA)
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (번호, id, 한글 제목, 영어 제목, 이모지, 분류)
TOPICS = [
    (1, "countries", "주요 30개국", "30 Countries", "🌍", "여행"),
    (2, "hotel", "호텔에서", "At a Hotel", "🏨", "여행"),
    (3, "airport", "공항에서", "At the Airport", "✈️", "여행"),
    (4, "customs", "입국 심사", "Immigration", "🛃", "여행"),
    (5, "directions", "길 묻기", "Asking Directions", "🧭", "여행"),
    (6, "taxi", "택시 타기", "Taking a Taxi", "🚕", "여행"),
    (7, "subway", "지하철 타기", "Taking the Subway", "🚇", "여행"),
    (8, "bus", "버스 타기", "Taking the Bus", "🚌", "여행"),
    (9, "train", "기차표 사기", "Buying Train Tickets", "🚆", "여행"),
    (10, "rentalcar", "렌터카 빌리기", "Renting a Car", "🚗", "여행"),
    (11, "sightseeing", "관광지에서", "Sightseeing", "📸", "여행"),
    (12, "shopping", "쇼핑하기", "Shopping", "🛍️", "쇼핑"),
    (13, "clothes", "옷 사기", "Buying Clothes", "👕", "쇼핑"),
    (14, "shoes", "신발 사기", "Buying Shoes", "👟", "쇼핑"),
    (15, "market", "시장에서", "At the Market", "🧺", "쇼핑"),
    (16, "supermarket", "마트에서", "At the Supermarket", "🛒", "쇼핑"),
    (17, "convenience", "편의점에서", "At the Convenience Store", "🏪", "쇼핑"),
    (18, "pharmacy", "약국에서", "At the Pharmacy", "💊", "건강"),
    (19, "hospital", "병원에서", "At the Hospital", "🏥", "건강"),
    (20, "dentist", "치과에서", "At the Dentist", "🦷", "건강"),
    (21, "cold", "감기와 몸살", "A Cold", "🤒", "건강"),
    (22, "emergency", "응급실에서", "At the Emergency Room", "🚑", "건강"),
    (23, "eyedoctor", "안과에서", "At the Eye Doctor", "👁️", "건강"),
    (24, "reservation", "식당 예약", "Reserving a Table", "🍽️", "식당"),
    (25, "ordering", "음식 주문", "Ordering Food", "📋", "식당"),
    (26, "cafe", "카페에서", "At a Cafe", "☕", "식당"),
    (27, "fastfood", "패스트푸드점", "At a Fast Food Place", "🍔", "식당"),
    (28, "foodtalk", "맛 이야기", "Talking About Food", "😋", "식당"),
    (29, "streetfood", "길거리 음식", "Street Food", "🌭", "식당"),
    (30, "dessert", "디저트 가게", "At a Dessert Shop", "🍰", "식당"),
    (31, "firstday", "학교 첫날", "First Day of School", "🎒", "학교"),
    (32, "inclass", "수업 시간", "In Class", "📚", "학교"),
    (33, "homework", "숙제와 과제", "Homework", "📝", "학교"),
    (34, "exam", "시험 준비", "Getting Ready for a Test", "✏️", "학교"),
    (35, "friends", "친구 사귀기", "Making Friends", "🤝", "학교"),
    (36, "groupproject", "조별 과제", "A Group Project", "👥", "학교"),
    (37, "library", "도서관에서", "At the Library", "📖", "학교"),
    (38, "pe", "체육 시간", "In PE Class", "🏃", "학교"),
    (39, "afterschool", "방과 후 활동", "After-School Activities", "🎨", "학교"),
    (40, "graduation", "졸업식", "Graduation Day", "🎓", "학교"),
    (41, "firstwork", "회사 첫 출근", "First Day at Work", "💼", "직장"),
    (42, "meeting", "회의에서", "In a Meeting", "🗣️", "직장"),
    (43, "emailphone", "이메일과 전화", "Email and Phone Calls", "📧", "직장"),
    (44, "smalltalk", "동료와 잡담", "Small Talk at Work", "💬", "직장"),
    (45, "overtime", "야근과 휴가", "Overtime and Vacation", "🌙", "직장"),
    (46, "interview", "면접 보기", "A Job Interview", "🤵", "직장"),
    (47, "parttime", "아르바이트", "A Part-Time Job", "🧑‍🍳", "직장"),
    (48, "bank", "은행에서", "At the Bank", "🏦", "생활"),
    (49, "postoffice", "우체국에서", "At the Post Office", "📮", "생활"),
    (50, "office", "관공서에서", "At a Government Office", "🏛️", "생활"),
    (51, "findinghome", "집 구하기", "Finding a Home", "🏠", "생활"),
    (52, "moving", "이사하기", "Moving Day", "📦", "생활"),
    (53, "chores", "집안일", "Household Chores", "🧹", "생활"),
    (54, "cooking", "요리하기", "Cooking", "🍳", "생활"),
    (55, "cleaning", "청소와 정리", "Cleaning Up", "🧽", "생활"),
    (56, "pets", "반려동물", "Pets", "🐶", "생활"),
    (57, "family", "가족과 대화", "Talking with Family", "👨‍👩‍👧", "생활"),
    (58, "plans", "친구와 약속", "Making Plans with Friends", "📅", "생활"),
    (59, "birthday", "생일 파티", "A Birthday Party", "🎂", "생활"),
    (60, "gift", "선물 고르기", "Choosing a Gift", "🎁", "생활"),
    (61, "dating", "데이트", "Going on a Date", "💕", "생활"),
    (62, "sorry", "사과와 화해", "Saying Sorry", "🙏", "감정"),
    (63, "praise", "칭찬하기", "Giving Compliments", "👍", "감정"),
    (64, "thanks", "감사 표현", "Saying Thank You", "😊", "감정"),
    (65, "favor", "부탁하기", "Asking a Favor", "🙋", "감정"),
    (66, "refuse", "거절하기", "Saying No", "🙅", "감정"),
    (67, "opinion", "의견 말하기", "Sharing Opinions", "💭", "감정"),
    (68, "feelings", "기분 표현", "Talking About Feelings", "😢", "감정"),
    (69, "comfort", "걱정과 위로", "Worry and Comfort", "🤗", "감정"),
    (70, "angry", "화남과 다툼", "Anger and Arguments", "😠", "감정"),
    (71, "weather", "날씨 이야기", "Talking About Weather", "🌤️", "날씨"),
    (72, "seasons", "계절과 옷차림", "Seasons and Clothes", "🧥", "날씨"),
    (73, "rainy", "비 오는 날", "A Rainy Day", "☔", "날씨"),
    (74, "snowy", "눈 오는 날", "A Snowy Day", "❄️", "날씨"),
    (75, "airquality", "미세먼지와 건강", "Fine Dust and Health", "😷", "날씨"),
    (76, "sportsgame", "스포츠 경기", "Watching Sports", "🏟️", "스포츠"),
    (77, "soccer", "축구", "Soccer", "⚽", "스포츠"),
    (78, "baseball", "야구", "Baseball", "⚾", "스포츠"),
    (79, "basketball", "농구", "Basketball", "🏀", "스포츠"),
    (80, "swimming", "수영", "Swimming", "🏊", "스포츠"),
    (81, "gym", "헬스장", "At the Gym", "💪", "스포츠"),
    (82, "hiking", "등산", "Hiking", "⛰️", "스포츠"),
    (83, "cycling", "자전거", "Riding a Bike", "🚲", "스포츠"),
    (84, "camping", "캠핑", "Camping", "⛺", "스포츠"),
    (85, "movie", "영화관", "At the Movies", "🎬", "여가"),
    (86, "concert", "콘서트", "At a Concert", "🎤", "여가"),
    (87, "karaoke", "노래방", "Karaoke", "🎶", "여가"),
    (88, "games", "게임과 취미", "Games and Hobbies", "🎮", "여가"),
    (89, "reading", "독서", "Reading Books", "📕", "여가"),
    (90, "travelplan", "여행 계획", "Planning a Trip", "🗺️", "여가"),
]

PALETTE = [
    ("#E0F2FE", "#0369A1"),
    ("#FEF3C7", "#B45309"),
    ("#DCFCE7", "#15803D"),
    ("#FCE7F3", "#BE185D"),
    ("#EDE9FE", "#6D28D9"),
    ("#FFEDD5", "#C2410C"),
    ("#CCFBF1", "#0F766E"),
    ("#FEE2E2", "#B91C1C"),
]


def main():
    with open(os.path.join(ROOT, "pilot_spec.json"), encoding="utf-8") as f:
        spec = json.load(f)
    pilots = {t["id"]: t for t in spec["pilot_topics"]}

    topics = []
    for num, tid, ko, en, emoji, cat in TOPICS:
        bg, fg = PALETTE[(num - 1) % len(PALETTE)]
        item = {
            "num": num,
            "id": tid,
            "title_ko": ko,
            "title_en": en,
            "emoji": emoji,
            "category": cat,
            "color": bg,
            "ink": fg,
        }
        if tid in pilots:
            p = pilots[tid]
            item.update(
                {
                    "active": True,
                    "icon": p["icon"],
                    "img_dir": p["img_dir"],
                    "audio_dir": f"assets/audio/{tid}",
                    "sentence_count": len(p["sentences"]),
                    "sentences": p["sentences"],
                }
            )
        else:
            item.update({"active": False, "sentence_count": 0})
        topics.append(item)

    assert len(topics) == 90, len(topics)
    ids = [t["id"] for t in topics]
    assert len(set(ids)) == 90

    data = {
        "version": "2026-12-11",
        "app": "영어회화 90",
        "categories": ["여행", "쇼핑", "식당", "학교", "직장", "생활", "건강", "감정", "날씨", "스포츠", "여가"],
        "topics": topics,
    }

    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "topics.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    with open(os.path.join(ROOT, "data", "pilot_data.js"), "w", encoding="utf-8") as f:
        f.write("/* 자동 생성 파일: tools/build_data.py 가 pilot_spec.json 으로 만듭니다. 직접 고치지 마세요. */\n")
        f.write("window.CONV_DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    active = [t for t in topics if t["active"]]
    print("topics:", len(topics), "active:", [t["id"] for t in active])
    print("sentences:", sum(t["sentence_count"] for t in active))
    print("wrote data/topics.json, data/pilot_data.js")


if __name__ == "__main__":
    main()
