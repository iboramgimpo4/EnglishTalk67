#!/usr/bin/env python3
"""토픽 24·25·26(식당 예약 · 음식 주문 · 카페) 문장·사진 프롬프트 스펙과 토픽 JSON을 만든다.

출력:
  tools/prompts/24_reservation.json   (사진/음원 생성용 원본)
  tools/prompts/25_ordering.json
  tools/prompts/26_cafe.json
  data/topics/24_reservation.json     (앱이 merge_topics.py 로 합치는 개별 토픽)
  data/topics/25_ordering.json
  data/topics/26_cafe.json
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PEOPLE = (
    "The recurring subject is a Korean woman in her early twenties with long dark hair, "
    "wearing a beige trench coat over a white shirt."
)
BASE_PHOTO = (
    "Photorealistic candid lifestyle photograph, realistic natural skin tones, "
    "shot on a full-frame camera with a 35mm lens, shallow depth of field, "
    "no text, no letters, no logos, no watermark"
)

TOPICS = [
    {
        "num": 24,
        "id": "reservation",
        "title_ko": "식당 예약",
        "title_en": "Reserving a Table",
        "emoji": "🍽️",
        "category": "식당",
        "color": "#FEF3C7",
        "ink": "#B45309",
        "icon_prompt": (
            "A perfect square 3D realistic icon on a pure white background: a circular gold-rimmed medal badge "
            "containing a realistic miniature restaurant scene of a round table set with a white tablecloth, "
            "two wine glasses, a small candle and a folded napkin, warm evening light, glossy gold ring, "
            "soft studio lighting, centered composition, no text, no letters, no watermark"
        ),
        "style": (
            f"{BASE_PHOTO}. Warm modern restaurant interior with soft window light. {PEOPLE}"
        ),
        "rows": [
            ("Hi, I'd like to make a reservation.", "안녕하세요, 예약하고 싶어요.",
             "the woman standing at the wooden host stand at the entrance of a warm restaurant, talking to a smiling hostess who holds a small reservation book, wide shot of the dining room behind them"),
            ("Do you have a table for four tonight?", "오늘 저녁에 네 명 앉을 자리 있나요?",
             "the woman holding up four fingers while speaking to the hostess at the host stand, an empty set dining room with several free tables visible in the background"),
            ("Around seven would be perfect.", "7시쯤이면 딱 좋아요.",
             "the woman pointing at her wristwatch and smiling at the hostess, who taps a tablet reservation screen on the podium, evening restaurant light"),
            ("We'd like to sit outside if possible.", "가능하면 야외에 앉고 싶어요.",
             "the woman gesturing through a glass door toward a sunlit outdoor terrace with empty tables, chairs and small potted plants, the hostess standing beside her"),
            ("Do you have a table by the window?", "창가 자리 있나요?",
             "the woman and the hostess looking toward a free table beside large windows overlooking a city street, daylight streaming in"),
            ("We have a reservation under Kim.", "김 이름으로 예약했어요.",
             "the woman arriving with three friends at the host stand and speaking to the hostess, who checks a list on her tablet, coats and bags over their arms"),
            ("We're a party of six.", "저희 여섯 명이에요.",
             "a group of six young friends standing together at the host stand, the woman counting on her fingers while the hostess listens"),
            ("Is it possible to add one more person?", "한 명 더 추가할 수 있을까요?",
             "the woman at the host stand holding up one extra finger with a hopeful expression, her friends waiting behind her, the hostess looking at the table chart"),
            ("I'd like to change my reservation to Friday.", "예약을 금요일로 바꾸고 싶어요.",
             "close view of the woman on the phone at home beside a wall calendar, her finger resting on a Friday square, a cup of tea on the table"),
            ("I need to cancel tonight's reservation.", "오늘 저녁 예약을 취소해야 해요.",
             "the woman sitting at her kitchen table with a phone to her ear and an apologetic expression, a coat and bag hung on the chair beside her"),
            ("I'm calling to confirm my reservation.", "예약을 확인하려고 전화드렸어요.",
             "the woman standing on the sidewalk outside a restaurant entrance, phone to her ear, looking at the lit restaurant door in the evening"),
            ("We'll be about ten minutes late.", "10분 정도 늦을 것 같아요.",
             "the woman walking quickly along an evening city street toward a restaurant, checking her watch and holding a phone to her ear"),
            ("Could you hold our table for fifteen minutes?", "15분만 자리를 잡아 주실 수 있나요?",
             "the woman on the phone outside the restaurant making a calm wait gesture with her open palm, city lights behind her"),
            ("Do you take walk-ins?", "예약 없이도 들어갈 수 있나요?",
             "the woman standing at the host stand asking the hostess, who opens her palm in a welcoming gesture toward the dining room, no reservation book in sight"),
            ("How long is the wait?", "얼마나 기다려야 하나요?",
             "the woman asking at a busy restaurant lobby where several guests sit on a waiting bench, the hostess holding a small buzzer"),
            ("Could we wait at the bar?", "바에서 기다려도 될까요?",
             "the woman and a friend sitting on bar stools with small drinks, a bartender polishing a glass behind a wooden bar, warm pendant lights"),
            ("Do you have a high chair for a toddler?", "아기용 의자 하나 있나요?",
             "the woman lifting a wooden high chair beside a table while a friend holds a toddler in her arms, a waiter helping in a family restaurant"),
            ("Is there parking near the restaurant?", "식당 근처에 주차할 곳이 있나요?",
             "the woman talking with a doorman outside the restaurant entrance, a row of parked cars behind them in the evening"),
            ("Is there a dress code?", "복장 규정이 있나요?",
             "the woman looking down at her own outfit in a tall mirror by the restaurant entrance, smoothing her coat while a hostess waits nearby"),
            ("Do you have a private room?", "개인실이 있나요?",
             "the woman opening the door of a small private dining room with a round table, upholstered chairs and a warm chandelier, the hostess showing the way"),
            ("Is there a deposit for the reservation?", "예약금이 있나요?",
             "the woman holding a credit card over a small payment terminal at the host stand, the hostess guiding her hand, restaurant lobby background"),
            ("It's my mom's birthday.", "엄마 생신이거든요.",
             "the woman sitting beside her mother at a warmly lit restaurant table with a small birthday cake and one candle, both smiling"),
            ("Could we have a table away from the door?", "문에서 먼 자리로 주시겠어요?",
             "the woman pointing toward a table at the back of the restaurant far from the entrance door, the hostess holding menus and looking that way"),
            ("We'd like a quiet corner, please.", "조용한 구석 자리로 부탁드려요.",
             "the woman settling into a corner table surrounded by green plants and a candle, quiet empty restaurant around her"),
            ("Are you fully booked on Saturday?", "토요일은 예약이 다 찼나요?",
             "the woman leaning on the host stand with a disappointed face while the hostess shows her a tablet schedule filled with small colored dots"),
            ("What time do you close?", "몇 시에 문을 닫으세요?",
             "the woman talking with the hostess at the restaurant door at night, warm light spilling from inside, an unlettered sign above the door"),
            ("Can we book a table for next weekend?", "다음 주말로 예약할 수 있나요?",
             "the woman on the phone sitting on a sofa at home with a notebook on her knee and a pen in her hand, afternoon light through the window"),
            ("My friend is allergic to nuts.", "제 친구가 견과류 알레르기가 있어요.",
             "the woman talking seriously with a waiter at the table, one hand raised while her friend beside her nods, a bowl of mixed nuts on the table"),
            ("Could you write the address down for me?", "주소를 적어 주시겠어요?",
             "the hostess writing on a small notepad at the podium while the woman leans in to look, warm restaurant entrance light"),
            ("Great, see you at seven on Friday.", "좋아요, 금요일 7시에 뵐게요.",
             "the woman waving goodbye to the hostess while stepping out of the restaurant door, evening street behind her, satisfied smile"),
        ],
    },
    {
        "num": 25,
        "id": "ordering",
        "title_ko": "음식 주문",
        "title_en": "Ordering Food",
        "emoji": "📋",
        "category": "식당",
        "color": "#FFE4E6",
        "ink": "#BE123C",
        "icon_prompt": (
            "A perfect square 3D realistic icon on a pure white background: a circular gold-rimmed medal badge "
            "containing a realistic miniature scene of a white plate with a juicy grilled chicken breast and colorful "
            "vegetables, a silver fork and knife resting beside it, warm light, glossy gold ring, soft studio lighting, "
            "centered composition, no text, no letters, no watermark"
        ),
        "style": (
            f"{BASE_PHOTO}. Cozy American diner-style restaurant table with wooden surfaces and warm light. {PEOPLE}"
        ),
        "rows": [
            ("Could we see the menu, please?", "메뉴판 좀 볼 수 있을까요?",
             "the woman seated at a wooden table holding a folded menu in both hands, her friend across from her, a waiter approaching"),
            ("Do you have a kids' menu?", "어린이 메뉴 있나요?",
             "the woman at the table with a little boy beside her, asking a waiter who holds out a small colorful children's menu card"),
            ("What do you recommend?", "뭐가 맛있어요?",
             "the woman pointing at the open menu while the waiter leans in and points to a dish, both smiling"),
            ("What's today's special?", "오늘의 특선 메뉴는 뭐예요?",
             "a waiter presenting a plate of the day's special dish to the woman at her table, steam rising, she looks curious"),
            ("We're ready to order.", "주문할 준비됐어요.",
             "the woman raising her hand slightly with a closed menu in front of her, catching the waiter's eye across the dining room"),
            ("I'll have the grilled chicken.", "그릴드 치킨으로 할게요.",
             "the waiter setting down a plate of golden grilled chicken with vegetables in front of the woman, her hands unfolded on the table"),
            ("Could I get the same thing?", "저도 같은 걸로 주시겠어요?",
             "two identical plates of tomato pasta in front of the woman and her friend, both laughing, twirling forks"),
            ("I'd like mine medium, please.", "제 고기는 미디엄으로 해 주세요.",
             "close view of the woman cutting into a medium-cooked steak on her plate, pink center visible, the waiter standing beside the table"),
            ("Is this dish spicy?", "이거 매운 음식인가요?",
             "the woman pointing at a bright red dish on the menu while the waiter explains, her friend eyeing the dish"),
            ("Could I have it not spicy?", "안 맵게 해 주실 수 있나요?",
             "the woman holding her palm up in a mild gesture toward the waiter, who is holding a plate of red chili noodles"),
            ("No onions, please.", "양파는 빼 주세요.",
             "the woman pointing at the chopped onions in a fresh salad and shaking her head slightly, waiter listening with a notepad"),
            ("I'm allergic to shrimp.", "저는 새우 알레르기가 있어요.",
             "the woman showing her phone screen with an allergy note to the waiter, a plate of grilled shrimp on the table beside her"),
            ("Does this dish have any meat in it?", "이 요리에 고기가 들어 있나요?",
             "the woman pointing at a bowl of mixed noodles with a question on her face, the waiter leaning closer to look"),
            ("Do you have a vegetarian option?", "채식 메뉴도 있나요?",
             "the woman pointing at a green vegetable dish on the menu while the waiter nods and gestures toward the kitchen"),
            ("Could I get a side of fries?", "감자튀김을 사이드로 주시겠어요?",
             "a basket of golden french fries placed beside the woman's burger, her hand reaching for one"),
            ("We'll take two of these.", "이거 두 개 주세요.",
             "the woman holding up two fingers and pointing at a plate of dumplings, the waiter writing on his notepad"),
            ("Could we get some more water?", "물 좀 더 주시겠어요?",
             "a waiter pouring water from a glass pitcher into the woman's empty glass, she smiles and thanks him"),
            ("Can I get a refill on my soda?", "콜라 리필해 주실 수 있나요?",
             "the waiter refilling the woman's soda glass with a straw in it at the table, condensation on the glass"),
            ("Could I have another fork?", "포크 하나 더 주시겠어요?",
             "the woman holding up her fork with a small apologetic smile while the waiter hands her a clean one"),
            ("Could I get some extra napkins?", "냅킨 좀 더 주시겠어요?",
             "the woman holding a thin paper napkin and asking the waiter, who brings a napkin dispenser to the table"),
            ("I think there's been a mistake with my order.", "제 주문이 잘못 나온 것 같아요.",
             "the woman looking with a puzzled expression at a pizza in front of her while pointing at it, the waiter checking his notepad"),
            ("My food hasn't come yet.", "제 음식이 아직 안 나왔어요.",
             "the woman sitting at an empty place setting while her two friends are already eating, a waiter passing behind her"),
            ("How much longer will it take?", "얼마나 더 걸릴까요?",
             "the woman asking the waiter with a patient expression, pointing at her empty table setting, a wall clock behind them"),
            ("This is really delicious.", "이거 정말 맛있어요.",
             "the woman holding a fork of pasta near her mouth with her eyes closed in delight, her friend laughing across the table"),
            ("Could I get some more sauce?", "소스 좀 더 주시겠어요?",
             "the waiter pouring sauce from a small jug onto the woman's plate, she watches happily"),
            ("Could I have this to go?", "이거 포장해 주시겠어요?",
             "the waiter handing the woman a paper takeaway bag at her table, her half-finished meal plate beside her"),
            ("Can I get a box for the leftovers?", "남은 거 담아 갈 통 주시겠어요?",
             "the woman pointing at a half-eaten plate of pasta while the waiter brings a clear takeaway container"),
            ("Could we pay separately?", "따로 계산할 수 있나요?",
             "the woman and her friend at the table each holding a card over two separate small payment terminals, the waiter between them"),
            ("The check, please.", "계산서 주세요.",
             "a waiter placing a small black bill folder on the wooden table in front of the woman, she reaches for it"),
            ("Can I pay by card?", "카드로 계산해도 될까요?",
             "the woman tapping her credit card on a handheld card reader held out by the waiter, warm restaurant light"),
        ],
    },
    {
        "num": 26,
        "id": "cafe",
        "title_ko": "카페에서",
        "title_en": "At a Cafe",
        "emoji": "☕",
        "category": "식당",
        "color": "#F0E0D0",
        "ink": "#8A4B22",
        "icon_prompt": (
            "A perfect square 3D realistic icon on a pure white background: a circular gold-rimmed medal badge "
            "containing a realistic miniature cafe scene of a warm ceramic cup of latte with rosetta latte art on a "
            "saucer, a golden croissant beside it on a small wooden board, glossy gold ring, soft studio lighting, "
            "centered composition, no text, no letters, no watermark"
        ),
        "style": (
            f"{BASE_PHOTO}. Cozy specialty coffee shop with warm wood, plants and soft window light. {PEOPLE}"
        ),
        "rows": [
            ("Hi, could I get an iced Americano?", "안녕하세요, 아이스 아메리카노 하나 주세요.",
             "the woman at the cafe counter receiving a tall clear cup of iced Americano from a smiling barista, ice cubes visible"),
            ("I'd like a large latte, please.", "라지 라테 한 잔 주세요.",
             "the woman holding a large ceramic cup of latte with rosetta art above a saucer, barista and espresso machine behind"),
            ("Could I get that hot instead?", "그거 따뜻한 걸로 바꿔 주시겠어요?",
             "the woman pointing at an iced drink on the counter and cupping her hands as if warm, the barista listening"),
            ("Do you have decaf?", "디카페인 있나요?",
             "the barista opening a glass jar of dark coffee beans for the woman, a small unlabeled bag on the counter"),
            ("Could I get soy milk in that?", "그거 두유로 해 주실 수 있나요?",
             "the barista pouring soy milk from a small paper carton into a cup at the counter, the woman watching"),
            ("Could you make it less sweet?", "덜 달게 해 주시겠어요?",
             "the woman pinching her fingers close together to signal a small amount while the barista holds a syrup pump"),
            ("Could I get one extra shot?", "샷 하나 추가해 주시겠어요?",
             "the barista pulling a fresh espresso shot into a small cup at the machine, the woman waiting at the counter"),
            ("Could I get some vanilla syrup?", "바닐라 시럽 넣어 주시겠어요?",
             "the barista pumping vanilla syrup into a paper cup, a bottle of syrup beside the machine, the woman nodding"),
            ("For here, please.", "여기서 마실게요.",
             "the woman sitting at a wooden table by the window with a ceramic mug, her coat draped over the chair, sunlight on the table"),
            ("To go, please.", "포장해 주세요.",
             "the woman at the counter receiving a paper cup with a cardboard sleeve and a lid, to-go cups stacked behind"),
            ("Could I have a lid and a straw?", "뚜껑이랑 빨대 주시겠어요?",
             "the woman holding a paper cup while the barista hands her a plastic lid and a wrapped straw above the counter"),
            ("What's your most popular drink?", "제일 잘 나가는 음료가 뭐예요?",
             "the woman asking the barista, who gestures toward a drink displayed on a wooden menu board with no readable letters"),
            ("Do you have any non-coffee drinks?", "커피 말고 다른 음료도 있나요?",
             "the woman looking at glass jars of tea leaves and a bottle of lemonade on the counter while the barista points to them"),
            ("Could I get a hot chocolate for my little brother?", "동생 줄 핫초코 하나 주세요.",
             "the woman handing a small mug of hot chocolate with whipped cream to a young boy sitting at a cafe table, both smiling"),
            ("What pastries do you have today?", "오늘 나온 빵은 뭐가 있어요?",
             "the woman leaning over a glass pastry case filled with croissants, muffins and scones, one hand on the glass"),
            ("Could you warm this up for me?", "이거 데워 주시겠어요?",
             "the barista lifting a croissant with tongs into a small counter oven while the woman waits, steam on the glass"),
            ("Is this cake gluten-free?", "이 케이크는 글루텐이 없나요?",
             "the woman pointing at a slice of cake inside the glass case while asking the barista, who looks at a small label card"),
            ("I'll also take a blueberry muffin.", "블루베리 머핀도 하나 주세요.",
             "the barista placing a blueberry muffin on a small plate for the woman at the counter"),
            ("What's the Wi-Fi password?", "와이파이 비밀번호가 뭐예요?",
             "the woman showing her phone to the barista, who points at a small card standing on the counter"),
            ("Is there a table with an outlet?", "콘센트 있는 자리가 있나요?",
             "the woman plugging her laptop charger into a wall outlet beside a wooden cafe table, laptop already open"),
            ("Could I sit upstairs?", "위층에 앉아도 될까요?",
             "the woman looking up a wooden staircase in the cafe, more tables and soft lamps visible on the upper floor"),
            ("Is this seat taken?", "여기 자리 비었나요?",
             "the woman standing beside an empty chair at a small cafe table, gesturing toward it while a seated guest looks up"),
            ("Could you turn the music down a little?", "음악 소리 조금 줄여 주시겠어요?",
             "the woman speaking to the barista and gesturing toward a ceiling speaker, the cafe quiet around them"),
            ("Do you have a loyalty card?", "스탬프 카드 있나요?",
             "the woman holding out a small paper stamp card at the counter, the barista looking at it"),
            ("Could I get a stamp, please?", "스탬프 하나 찍어 주세요.",
             "close view of the barista pressing a round stamp onto the woman's small card at the counter"),
            ("I think I got the wrong drink.", "제가 다른 음료를 받은 것 같아요.",
             "the woman at the counter pointing at a drink she was handed, a puzzled look, the barista checking the cup"),
            ("Could I change my order?", "주문을 바꿔도 될까요?",
             "the woman at the counter with one finger raised, talking to the barista who is holding a cup halfway to the machine"),
            ("Where can I get some water?", "물은 어디서 받아요?",
             "the woman filling a glass at a self-service water station with a glass dispenser beside the cafe counter"),
            ("What time do you close?", "몇 시에 문을 닫아요?",
             "the woman asking the barista at the counter in the evening, chairs stacked on tables and warm low lights"),
            ("Could I get a bag for this?", "이거 담을 봉투 하나 주시겠어요?",
             "the barista handing the woman a small paper bag holding a boxed cake, she smiles at the counter"),
        ],
    },
]


def main():
    prompt_dir = os.path.join(ROOT, "tools", "prompts")
    topic_dir = os.path.join(ROOT, "data", "topics")
    os.makedirs(prompt_dir, exist_ok=True)
    os.makedirs(topic_dir, exist_ok=True)

    for t in TOPICS:
        assert len(t["rows"]) == 30, (t["id"], len(t["rows"]))
        spec = {
            "num": t["num"],
            "id": t["id"],
            "title_ko": t["title_ko"],
            "title_en": t["title_en"],
            "icon_prompt": t["icon_prompt"],
            "style": t["style"],
            "sentences": [
                {"idx": i, "en": en, "ko": ko, "img_prompt": scene}
                for i, (en, ko, scene) in enumerate(t["rows"], start=1)
            ],
        }
        p = os.path.join(prompt_dir, f"{t['num']:02d}_{t['id']}.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=1)

        topic = {
            "num": t["num"],
            "id": t["id"],
            "title_ko": t["title_ko"],
            "title_en": t["title_en"],
            "emoji": t["emoji"],
            "category": t["category"],
            "color": t["color"],
            "ink": t["ink"],
            "active": True,
            "icon": f"assets/icons/topic_{t['num']:02d}.png",
            "img_dir": f"assets/img/{t['id']}",
            "audio_dir": f"assets/audio/{t['id']}",
            "sentence_count": 30,
            "sentences": [
                {"idx": i, "img": f"{i:02d}.jpg", "en": en, "ko": ko}
                for i, (en, ko, _) in enumerate(t["rows"], start=1)
            ],
        }
        q = os.path.join(topic_dir, f"{t['num']:02d}_{t['id']}.json")
        with open(q, "w", encoding="utf-8") as f:
            json.dump(topic, f, ensure_ascii=False, indent=1)
        print("wrote", p, "and", q)


if __name__ == "__main__":
    main()
