#!/usr/bin/env python3
"""토픽 27·28·29(패스트푸드점 · 맛 이야기 · 길거리 음식) 문장·사진 프롬프트 스펙과 토픽 JSON을 만든다.

출력:
  tools/prompts/27_fastfood.json / 28_foodtalk.json / 29_streetfood.json  (사진/음원 생성용 원본)
  data/topics/27_fastfood.json / 28_foodtalk.json / 29_streetfood.json    (앱이 merge_topics.py 로 합치는 개별 토픽)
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
        "num": 27,
        "id": "fastfood",
        "title_ko": "패스트푸드점",
        "title_en": "At a Fast Food Place",
        "emoji": "🍔",
        "category": "식당",
        "color": "#FEE2E2",
        "ink": "#B91C1C",
        "icon_prompt": (
            "A perfect square 3D realistic icon on a pure white background: a circular gold-rimmed medal badge "
            "containing a realistic miniature fast-food tray with a glossy cheeseburger, a red carton of golden fries "
            "and a plain red paper cup with a straw, tiny ketchup packets beside them, glossy gold ring, "
            "soft studio lighting, centered composition, no text, no letters, no watermark"
        ),
        "style": (
            f"{BASE_PHOTO}. Bright modern fast-food restaurant with red and yellow accents, "
            f"tiled service counter and plastic trays. {PEOPLE}"
        ),
        "rows": [
            ("Can I get the number two combo?", "2번 콤보 세트로 주세요.",
             "the woman at the counter pointing up at a menu board that shows only blurred food photos, a cashier in a red uniform nodding at the register"),
            ("Could I make it a large?", "라지로 바꿔 주시겠어요?",
             "the cashier holding a large empty paper cup beside a smaller one for the woman to choose, both standing at the counter"),
            ("What comes with the set?", "세트에는 뭐가 들어 있어요?",
             "the cashier gesturing at a tray holding a burger, golden fries and a drink while the woman leans in to look"),
            ("I'll have a double cheeseburger.", "더블 치즈버거로 할게요.",
             "the woman pointing at a burger photo on the counter menu while the cashier taps the register, burger warmer behind them"),
            ("No pickles on mine, please.", "제 건 피클은 빼 주세요.",
             "the cashier typing on the register while the woman shakes her head slightly with a small smile, a burger being assembled on the line behind"),
            ("Could I get extra ketchup?", "케첩 더 주시겠어요?",
             "the woman holding a paper tray of fries while the cashier hands her two plain unlabeled ketchup packets over the counter"),
            ("Is the chicken spicy?", "이 치킨은 매워요?",
             "the woman asking the cashier, who points at crispy fried chicken pieces in a warmer behind the counter, the woman looking curious"),
            ("Can I order at the kiosk?", "키오스크에서 주문해도 되나요?",
             "the woman standing at a self-order kiosk with a touchscreen showing only blurred food photos, her finger on the screen, a staff member nearby"),
            ("Which counter do I pick up at?", "어느 카운터에서 받아요?",
             "the woman standing between two counters looking at a tray with her order, a staff member pointing to the pickup counter"),
            ("Is it going to take long?", "오래 걸려요?",
             "the woman checking her phone at the counter of a half-empty dining room, staff working at the fry station behind her"),
            ("We're eating here.", "여기서 먹을게요.",
             "the woman carrying a tray with burgers and fries toward a booth by the window, her friend already seated and waving"),
            ("I'll eat it on the way.", "가면서 먹을게요.",
             "the woman stepping out of the fast-food restaurant holding a plain paper bag and a drink cup, the street visible through the glass door"),
            ("Can I use this coupon?", "이 쿠폰 쓸 수 있어요?",
             "the woman holding out a small blank paper coupon at the register while the cashier takes it, the coupon plain with no printing"),
            ("Can I order on the app?", "앱으로 주문해도 돼요?",
             "the woman showing her phone screen with a blurred order list to the cashier, both leaning toward the counter"),
            ("Could I get a cup of water?", "물 한 컵 주시겠어요?",
             "the cashier filling a small paper cup at the drink station while the woman waits with her tray"),
            ("Do you have a veggie burger?", "베지 버거 있어요?",
             "the woman asking the cashier, who points at a green-wrapped burger in the warmer, the plain wrapper unprinted"),
            ("Could I swap the fries for a salad?", "감자튀김 대신 샐러드로 바꿀 수 있어요?",
             "the woman pointing first at fries on the menu photo and then at a salad bowl in the display case, the cashier listening"),
            ("One more burger, please.", "버거 하나 더 주세요.",
             "the cashier placing a second wrapped burger on the woman's tray at the counter, the woman smiling"),
            ("Is there a play area for kids?", "아이들이 놀 곳이 있나요?",
             "the woman gesturing toward a small indoor play area with a slide and soft blocks where a child is playing, a staff member at the counter"),
            ("Could we get two straws?", "빨대 두 개 주시겠어요?",
             "the woman and a friend at a table with two drink cups, the cashier handing them two wrapped straws"),
            ("My order is missing the fries.", "제 주문에 감자튀김이 빠졌어요.",
             "the woman opening a paper bag on the counter while the cashier looks inside with an apologetic face, a tray of fries behind"),
            ("This isn't what I ordered.", "이건 제가 주문한 게 아니에요.",
             "the woman holding an open burger box toward the cashier, a different burger visible inside, both looking at it"),
            ("Could I get a refund?", "환불받을 수 있을까요?",
             "the woman at the register speaking to a manager in a dark polo shirt, a receipt in her hand, the cashier standing beside him"),
            ("There's no ice in the soda machine.", "음료 기계에 얼음이 없어요.",
             "the woman holding her cup under a drink dispenser with an empty ice chute, a staff member walking toward it"),
            ("Can we sit anywhere?", "아무 데나 앉아도 되나요?",
             "the woman holding a tray and gesturing at the empty booths in the dining room while a staff member nods"),
            ("Could you wipe this table?", "이 테이블 좀 닦아 주시겠어요?",
             "the woman standing beside a table with crumbs and a tray, a staff member arriving with a cloth and a spray bottle"),
            ("Is the drive-through open late?", "드라이브스루는 늦게까지 해요?",
             "the woman at the counter asking the cashier, a drive-through window and a car visible through the window behind them"),
            ("Could I get a kids' meal with a toy?", "장난감 들어 있는 어린이 세트 주세요.",
             "the woman handing a kids' meal box with a small plain toy figure to a young boy sitting in a booth"),
            ("Do you have a breakfast menu?", "아침 메뉴 있어요?",
             "the woman at the counter in soft morning light, the cashier pointing at a breakfast sandwich in the warmer"),
            ("That's all, thank you.", "그게 다예요, 감사합니다.",
             "the woman paying at the register with a card while the cashier smiles, her tray ready beside the register"),
        ],
    },
    {
        "num": 28,
        "id": "foodtalk",
        "title_ko": "맛 이야기",
        "title_en": "Talking About Taste",
        "emoji": "😋",
        "category": "식당",
        "color": "#E8F5E9",
        "ink": "#2E7D32",
        "icon_prompt": (
            "A perfect square 3D realistic icon on a pure white background: a circular gold-rimmed medal badge "
            "containing a realistic miniature silver tasting spoon holding a bite of steaming stew, a small red chili "
            "pepper and a golden fork crossed beside it, glossy gold ring, soft studio lighting, centered composition, "
            "no text, no letters, no watermark"
        ),
        "style": (
            f"{BASE_PHOTO}. Cozy home dining room and small neighborhood restaurants with warm wood, "
            f"ceramic dishes and soft daylight. {PEOPLE}"
        ),
        "rows": [
            ("This tastes amazing.", "이거 맛이 정말 좋아요.",
             "the woman at a home dining table holding a fork with a bite of pasta, eyes bright, steam rising from the plate"),
            ("It's a little too salty for me.", "저한테는 조금 짜요.",
             "the woman tasting soup from a spoon at the table with a slight frown, a small salt shaker beside her bowl"),
            ("It's not spicy at all.", "하나도 안 매워요.",
             "the woman holding a piece of red-sauced chicken with a surprised relaxed expression, a friend laughing across the table"),
            ("It's sweeter than I expected.", "생각보다 달아요.",
             "the woman holding a piece of cake on a fork and looking at it closely, a slice of cake on a plate before her"),
            ("The sauce is really rich.", "소스가 정말 진해요.",
             "close view of the woman dipping a piece of bread into a thick dark sauce on a ceramic plate"),
            ("I love the crispy texture.", "바삭한 식감이 정말 좋아요.",
             "the woman biting into a piece of fried chicken with a visibly crispy golden crust, more pieces on a plate"),
            ("It tastes like chicken.", "닭고기 맛이 나요.",
             "the woman chewing with a thoughtful look, a fork in her hand, a plate of sliced meat before her"),
            ("This is my favorite food.", "이게 제가 제일 좋아하는 음식이에요.",
             "the woman holding a bowl of steaming noodles close to her with a happy expression at a wooden table"),
            ("I'm not a big fan of mushrooms.", "저는 버섯을 별로 안 좋아해요.",
             "the woman pushing a few mushrooms to the side of her plate with her fork while a friend watches"),
            ("How does it taste?", "맛이 어때요?",
             "the woman leaning toward a friend who is tasting a dish, both at a warm restaurant table"),
            ("It smells amazing.", "냄새가 정말 좋아요.",
             "the woman leaning over a pot on the stove with her eyes closed as steam rises, a kitchen behind her"),
            ("Could you pass me the salt?", "소금 좀 건네주시겠어요?",
             "the woman reaching across the table while a friend hands her a small salt shaker"),
            ("It needs a little more pepper.", "후추가 조금 더 필요해요.",
             "the woman grinding black pepper over her plate with a wooden pepper mill"),
            ("This is way better than the last one.", "이게 지난번 것보다 훨씬 맛있어요.",
             "the woman holding a slice of pizza, an open pizza box with a half-eaten pizza on the table beside her"),
            ("I could eat this every day.", "이거 매일 먹어도 좋겠어요.",
             "the woman holding a bowl of rice and stew with a grin, empty bowls around her on the table"),
            ("It's too greasy for me.", "저한테는 너무 기름져요.",
             "the woman dabbing her lips with a napkin, a plate of fried food in front of her, a slightly uneasy face"),
            ("The meat is so tender.", "고기가 정말 부드러워요.",
             "the woman cutting a piece of braised meat with a fork, the meat pulling apart, knife and fork in her hands"),
            ("It's not as good as it looks.", "보기만큼 맛있지는 않아요.",
             "the woman looking at a beautifully plated dessert with a doubtful expression, a spoon in her hand"),
            ("What's in this sauce?", "이 소스에 뭐가 들어 있어요?",
             "the woman pointing at a small bowl of sauce while a friend cooking at the counter explains, ingredients spread out"),
            ("Can you give me the recipe?", "조리법 좀 알려 주시겠어요?",
             "the woman holding a notebook and pen at a kitchen counter while a friend stirs a pot and laughs"),
            ("How do you make this?", "이거 어떻게 만들어요?",
             "the woman watching a friend stir a pan on the stove, both leaning over the kitchen counter"),
            ("I'm craving something sweet.", "단 게 자꾸 먹고 싶어요.",
             "the woman opening a kitchen cupboard and looking at a plain cookie tin, a mug on the counter beside her"),
            ("Let's try something new today.", "오늘은 새로운 걸 먹어 봐요.",
             "the woman and a friend standing at a food counter looking at unfamiliar dishes, bright and curious"),
            ("I'll try a bite.", "한 입만 먹어 볼게요.",
             "the woman reaching her fork toward a friend's plate while the friend holds it out to her"),
            ("It's an acquired taste.", "먹다 보면 좋아지는 맛이에요.",
             "the woman sipping a dark drink with a complicated expression while a friend smiles knowingly"),
            ("It goes well with rice.", "밥이랑 잘 어울려요.",
             "the woman placing a piece of grilled fish beside a bowl of rice on the table"),
            ("It's a bit bland.", "좀 심심해요.",
             "the woman tasting a bowl of clear soup with a flat expression, a spoon in her hand"),
            ("This is exactly what I wanted.", "딱 원하던 맛이에요.",
             "the woman holding a warm bowl with both hands and a satisfied closed-eye smile, steam rising"),
            ("I'm stuffed.", "배불러서 더 못 먹겠어요.",
             "the woman leaning back in her chair with a hand on her stomach, empty plates on the table, a friend laughing"),
            ("You should try this sometime.", "이거 한번 먹어 봐요.",
             "the woman pushing a plate of food toward a friend across the table with a smile"),
        ],
    },
    {
        "num": 29,
        "id": "streetfood",
        "title_ko": "길거리 음식",
        "title_en": "Street Food",
        "emoji": "🍢",
        "category": "식당",
        "color": "#FFF1E6",
        "ink": "#C2410C",
        "icon_prompt": (
            "A perfect square 3D realistic icon on a pure white background: a circular gold-rimmed medal badge "
            "containing a realistic miniature street food stall with three skewers grilling over glowing coals, "
            "a paper cup of red sauce beside them and a wisp of steam, glossy gold ring, soft studio lighting, "
            "centered composition, no text, no letters, no watermark"
        ),
        "style": (
            f"{BASE_PHOTO}. Lively outdoor night street-food market with steaming stalls, griddles, "
            f"paper cups and string lights, signs blurred with no readable letters. {PEOPLE}"
        ),
        "rows": [
            ("What are you selling?", "여기서 뭐 파세요?",
             "the woman standing before a street food stall with steaming pots, the vendor lifting a lid, string lights overhead"),
            ("How much is one skewer?", "꼬치 하나에 얼마예요?",
             "the woman pointing at a row of skewers on a charcoal grill while the vendor holds up his fingers, smoke rising"),
            ("Two of the spicy ones, please.", "매운 걸로 두 개 주세요.",
             "the vendor handing two red-sauced skewers in a paper cup to the woman, the grill behind them"),
            ("Is it very spicy?", "많이 매워요?",
             "the woman pointing at a red pot of simmering food and fanning her mouth, the vendor laughing"),
            ("Can I get it less spicy?", "덜 맵게 해 주실 수 있어요?",
             "the vendor spooning sauce from a milder pot into a paper cup for the woman, steam rising between them"),
            ("What's inside this?", "이거 안에 뭐가 들어 있어요?",
             "close view of the woman holding a golden fried pastry while the vendor explains with a gesture, the stall behind"),
            ("Is this vegetarian?", "이거 채식이에요?",
             "the woman asking the vendor, who points at vegetable skewers on the stall, the woman nodding"),
            ("Could I get it without the sauce?", "소스 빼고 주시겠어요?",
             "the vendor holding a skewer over the grill while the woman raises her palm to signal no sauce, steam rising"),
            ("One cup of tteokbokki, please.", "떡볶이 한 컵 주세요.",
             "the vendor filling a paper cup with rice cakes and fish cakes from a steaming tray, the woman watching the ladle"),
            ("Could you cut it in half?", "반으로 잘라 주시겠어요?",
             "the vendor cutting a long fried snack in half with scissors and placing both pieces into a paper bag"),
            ("Can I have a wet wipe?", "물티슈 하나 주시겠어요?",
             "the woman holding a paper cup of food while the vendor hands her a small plain wipe packet"),
            ("I'll pay in cash.", "현금으로 낼게요.",
             "the woman handing a folded bill to the vendor, a small plain cash box on the stall counter"),
            ("Can I tap my card here?", "카드 대고 결제해도 돼요?",
             "the woman tapping a card on a small card reader at the stall counter while the vendor nods"),
            ("Where should I throw this away?", "이거 어디에 버려요?",
             "the woman holding an empty paper cup and looking around while the vendor points toward a trash bin at the corner"),
            ("Is this safe to eat raw?", "이거 날로 먹어도 돼요?",
             "the woman pointing at a plate of raw seafood on ice, the vendor shaking his head and pointing at the grill"),
            ("How do I eat this?", "이거 어떻게 먹어요?",
             "the vendor showing the woman how to hold a long skewer, both laughing, the stall behind them"),
            ("Could I get it in a cup?", "컵에 담아 주시겠어요?",
             "the vendor pouring a hot drink from a kettle into a paper cup while the woman holds out both hands"),
            ("It's hot! I burned my tongue.", "뜨거워서 혀를 데었어요.",
             "the woman fanning her mouth after a bite of steaming food, a friend laughing and handing her a water bottle"),
            ("This is the best hotteok I've ever had.", "이 호떡이 제가 먹어 본 것 중 최고예요.",
             "the woman holding a sweet filled pancake with syrup visible while the vendor smiles at the griddle"),
            ("Will you be here tomorrow?", "내일도 여기 계세요?",
             "the woman asking the vendor, who nods and gestures at his stall, string lights overhead"),
            ("Could I get one more of these?", "이거 하나 더 주세요.",
             "the woman pointing at the last skewer in her hand while the vendor reaches for another from the tray"),
            ("It's cheaper if I buy three, right?", "세 개 사면 더 싸죠?",
             "the woman holding up three fingers at the stall, the vendor counting on his hand and nodding"),
            ("Can I try a sample?", "맛보기로 먹어 봐도 돼요?",
             "the vendor holding out a small bite on a toothpick to the woman, a sample plate on the stall"),
            ("The line is really long.", "줄이 정말 길어요.",
             "a long line of people waiting in front of a busy street food stall at night, the woman near the end beside a friend"),
            ("Do you sell drinks too?", "음료도 파세요?",
             "the woman looking at bottles and cans lined up in a cooler at the stall while the vendor opens the lid"),
            ("Could you put them in separate bags?", "따로따로 봉투에 담아 주시겠어요?",
             "the vendor putting two portions of food into two separate plain paper bags, the woman pointing at each"),
            ("I'll come back for more.", "더 사러 다시 올게요.",
             "the woman walking away from the stall with a paper bag, turning back with a wave, the vendor waving"),
            ("This is perfect for a cold day.", "추운 날 먹기 딱이에요.",
             "the woman holding a steaming cup with both hands on a cold evening street, her breath visible, a scarf around her neck"),
            ("Street food is the best part of traveling.", "여행에서 길거리 음식이 제일 재미있어요.",
             "the woman standing in a lively night market street lined with food stalls, signs and lanterns blurred with no readable letters"),
            ("Is there a mild one for kids?", "아이 먹기 편한 걸로 있나요?",
             "the woman standing with a young boy at the stall while the vendor points at a mild snack, both of them looking"),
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
