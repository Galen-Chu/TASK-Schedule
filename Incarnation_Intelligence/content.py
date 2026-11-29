"""Editorial content library for 靈魂回溯與生成計劃 (rule-based, option A).

Naming convention (Galen, 2026-11-29): Human Design terms keep their
English original with a Chinese gloss in parentheses — e.g.
``Sacral（薦骨）``. Only SHORT names / keynotes are quoted (names and short
phrases are not copyrightable); every interpretive sentence below is
original Chinese writing for this report, not a translation of Ra Uru Hu /
Jovian Archive texts (Rave I'Ching line texts are copyrighted).

Voice rules — the report must strengthen the reader's own authority, not
become a new outside authority:
  * invitation, not instruction（「可以試試」而非「你應該」）
  * questions, not predictions; no negative forecasts
  * every day closes by handing the decision back to the reader's authority
"""


def term(en, zh):
    """``English（中文）`` — the house style for every HD term."""
    return f"{en}（{zh}）"


# ---- Type -------------------------------------------------------------------------
TYPES = {
    "generator": {
        "en": "Generator", "zh": "生產者",
        "strategy": ("To Respond", "等待回應"),
        "signature": ("Satisfaction", "滿足"),
        "not_self": ("Frustration", "挫折"),
        "anchor": "你的能量不需要靠「主動去找事做」來證明。讓生活先把東西端到你面前——一個提問、一個邀請、一件剛好出現的事——再聽身體深處「嗯哼／嗯嗯」的回應。滿足感是你走對路的訊號，挫折感只是提醒你：剛剛那件事，可能不是你身體選的。",
    },
    "manifesting_generator": {
        "en": "Manifesting Generator", "zh": "顯示生產者",
        "strategy": ("To Respond, then Inform", "回應後告知"),
        "signature": ("Satisfaction & Peace", "滿足與平靜"),
        "not_self": ("Frustration & Anger", "挫折與憤怒"),
        "anchor": "你可以快、可以多線並行，但起點仍是回應。身體說「要」之後，先告訴會受影響的人，再全速前進；跳過步驟不是錯，是你的節奏。",
    },
    "manifestor": {
        "en": "Manifestor", "zh": "顯示者",
        "strategy": ("To Inform", "告知"),
        "signature": ("Peace", "平靜"),
        "not_self": ("Anger", "憤怒"),
        "anchor": "你可以發起。行動前一句簡短的告知，會讓路上的阻力少很多——這不是請求許可，而是替自己的自由清出空間。",
    },
    "projector": {
        "en": "Projector", "zh": "投射者",
        "strategy": ("Wait for the Invitation", "等待邀請"),
        "signature": ("Success", "成功"),
        "not_self": ("Bitterness", "苦澀"),
        "anchor": "你的天賦是看見別人看不見的。當被認出、被邀請，你的洞見才會被真正聽見；不被邀請時，好好休息與研究，就是在準備。",
    },
    "reflector": {
        "en": "Reflector", "zh": "反映者",
        "strategy": ("Wait a Lunar Cycle", "等待一個月亮週期"),
        "signature": ("Surprise", "驚喜"),
        "not_self": ("Disappointment", "失望"),
        "anchor": "你像一面映照環境的鏡子。重大決定給自己一個月亮週期（約 28 天），在不同的日子裡感受它，答案會自己浮現。",
    },
}

AUTHORITIES = {
    "sacral": {
        "en": "Sacral Authority", "zh": "薦骨權威",
        "how": "把問題改成「是／不是」的問句，讓別人問你，或自己大聲問。先別想，注意肚臍下方的第一個聲音或身體反應：往前傾、發出「嗯哼」是要；縮回、沉默或「嗯嗯」是不要。頭腦事後可以講理由，但決定已經由身體做好了。",
        "check": "今天遇到選擇時，問自己一句是非題，聽身體的第一個聲音。",
    },
    "emotional": {
        "en": "Emotional Authority", "zh": "情緒權威",
        "how": "情緒是一道波，在高點與低點都不做重大決定。給自己一夜或幾天，等感受沉澱到清明再決定。",
        "check": "今天的重要決定，先讓它過一夜。",
    },
    "splenic": {
        "en": "Splenic Authority", "zh": "直覺權威",
        "how": "直覺只說一次、很安靜，而且只在當下。練習相信第一個微弱的「對／不對」的感覺。",
        "check": "今天留意那個只出現一次的小聲音。",
    },
    "ego_manifested": {
        "en": "Ego Authority (Manifested)", "zh": "意志力權威（顯示）",
        "how": "聽自己說出口的話：「我想要」「我願意承諾」。心真正想要的，說出來時會有力量。",
        "check": "今天說出口的承諾，是你心裡真的想要的嗎？",
    },
    "ego_projected": {
        "en": "Ego Authority (Projected)", "zh": "意志力權威（投射）",
        "how": "在被邀請時，問自己「這對我有什麼好處？我真的想要嗎？」",
        "check": "今天的邀請，對你有什麼好處？",
    },
    "self_projected": {
        "en": "Self-Projected Authority", "zh": "自我投射權威",
        "how": "把想法說給信任的人聽，不是為了聽建議，而是聽自己的聲音說出方向。",
        "check": "今天找一個人，說出你的方向，聽聽自己怎麼說。",
    },
    "mental": {
        "en": "Mental / Environmental Authority", "zh": "環境權威",
        "how": "在對的環境裡，和信任的人討論，從自己的言談與環境的感受中聽見答案。",
        "check": "今天留意哪個環境讓你說話最清楚。",
    },
    "lunar": {
        "en": "Lunar Authority", "zh": "月亮權威",
        "how": "重大決定等待一個完整的月亮週期，在不同日子裡反覆感受。",
        "check": "今天只觀察，不急著決定。",
    },
}

DEFINITIONS = {
    "none": ("No Definition", "無定義"),
    "single": ("Single Definition", "一分人"),
    "split": ("Split Definition", "二分人"),
    "triple_split": ("Triple Split", "三分人"),
    "quadruple_split": ("Quadruple Split", "四分人"),
}
DEFINITION_NOTES = {
    "triple_split": "你的能量分成三個獨立的區塊，各自完整。你需要的不是「被某個人接起來」，而是在不同的人與空間之間流動——公共場所、咖啡店、走在人群裡，都能自然地讓三塊連成一片。做決定時給自己一點時間，讓不同區塊都說到話。",
    "split": "你的能量分成兩塊，某些人會讓你感到「完整」。這是自然的吸引，但完整感本來就屬於你；給自己時間，答案會自己接上。",
    "single": "你的能量是一整片，處理事情連貫一致；不需要別人來補齊。",
    "quadruple_split": "你的能量分成四塊，慢下來是你的優勢；大決定給足時間。",
    "none": "你沒有固定定義的中心，像鏡子一樣映照環境——選擇讓你感覺好的環境，是你最重要的決定。",
}

PROFILE_LINES = {
    1: ("Investigator", "研究者", "需要穩固的基礎與資料，安全感來自「我研究過了」。"),
    2: ("Hermit", "隱士", "天生的才能在獨處中成熟，等待被召喚。"),
    3: ("Martyr", "烈士", "透過嘗試與碰撞學習，「錯誤」就是發現。"),
    4: ("Opportunist", "機會主義者", "機會來自熟悉的人際網絡。"),
    5: ("Heretic", "異端者", "別人會把期待投射到你身上，期待你帶來實際的解方。"),
    6: ("Role Model", "人生典範", "人生分三段：嘗試、觀察、成為示範。"),
}

CROSS_ANGLES = {
    "right_angle": ("Right Angle Cross", "右角度交叉", "個人命運：主要在自己的經歷中完成人生主題。"),
    "left_angle": ("Left Angle Cross", "左角度交叉", "跨個人命運：人生主題在與他人的相遇與關係中被啟動、被完成。"),
    "juxtaposition": ("Juxtaposition Cross", "並列交叉", "固定命運：沿著一條非常專屬的軌道前進。"),
}

# ---- Centers（具身：部位・空白時的智慧・身體練習） -----------------------------------
CENTERS = {
    "head": {
        "en": "Head", "zh": "頭頂", "body": "頭頂、松果體一帶",
        "defined": "你有固定的靈感與提問方式，問題會從你內在湧出。",
        "open": "你能感受到各種靈感壓力，智慧在於分辨「哪些問題值得想」。",
        "not_self": ("thinking about things that don't matter", "我是不是在想一些對我不重要的問題？"),
        "practice": "閉眼，把注意力放在頭頂，吸氣時想像一個問題浮上來，吐氣時問：「這是我的問題嗎？」不是的，就讓它隨吐氣離開。三輪即可。",
    },
    "ajna": {
        "en": "Ajna", "zh": "邏輯中心", "body": "眉心、雙眼後方",
        "defined": "你有穩定的思考方式，能把靈感整理成概念。",
        "open": "你能用很多種角度思考，智慧在於不必急著確定。",
        "not_self": ("trying to be certain", "我是不是在逼自己一定要確定？"),
        "practice": "雙手掌心搓熱，輕覆雙眼十秒，放下「必須想清楚」的力氣。",
    },
    "throat": {
        "en": "Throat", "zh": "喉嚨", "body": "喉嚨、聲帶、甲狀腺",
        "defined": "你有固定的表達與行動方式，聲音是穩定的。",
        "open": "你能用各種聲音說話，智慧在於等待被問到時再說。",
        "not_self": ("trying to attract attention", "我是不是在為了被注意而說話？"),
        "practice": "慢慢哼一個長音（嗯——），感受喉嚨的震動，讓聲音自然結束。",
    },
    "g": {
        "en": "G Center", "zh": "自我中心", "body": "胸骨中央、心口",
        "defined": "你有固定的身分感與方向，像磁鐵一樣吸引同路的人。",
        "open": "你能在不同環境中體驗不同的自己，智慧在於選對地方：地方對了，人就對了。",
        "not_self": ("looking for love and direction", "我是不是在向外尋找方向或被愛的證明？"),
        "practice": "一手放在胸口中央，感受心跳，對自己說：「我就在這裡。」",
    },
    "heart": {
        "en": "Heart / Ego", "zh": "意志力中心", "body": "心臟、胃、膽囊",
        "defined": "你有穩定的意志力，承諾說得出口也做得到。",
        "open": "你不需要靠證明自己來換取價值。你的價值本來就在，不必用意志力硬撐。",
        "not_self": ("trying to prove worth", "我是不是又在證明自己夠好？"),
        "practice": "把今天的待辦清單劃掉一件「只為了證明自己」的事，感受胸口鬆開的那一下。",
    },
    "sacral": {
        "en": "Sacral", "zh": "薦骨", "body": "下腹部、肚臍下方",
        "defined": "你有持續再生的生命能量，做對的事會越做越有力，晚上自然累到好睡。",
        "open": "你能放大別人的能量，智慧在於知道「夠了就是夠了」。",
        "not_self": ("not knowing when enough is enough", "我是不是已經夠了卻還在做？"),
        "practice": "手放下腹，吸氣讓腹部鼓起，問一個是非題，只聽第一個「嗯哼／嗯嗯」，不解釋。",
    },
    "solar": {
        "en": "Solar Plexus", "zh": "情緒中心", "body": "胃、胰、神經系統",
        "defined": "你有自己的情緒波，清明來自時間。",
        "open": "你能深刻感受到別人的情緒，甚至放大它們——那些情緒多半不是你的。智慧在於：感受它、看見它、讓它流過，不必替它負責，也不必為了避開衝突而說違心話。",
        "not_self": ("avoiding confrontation and truth", "我是不是為了避免衝突，沒說出真話？"),
        "practice": "察覺到情緒時，吐氣比吸氣長一倍（吸四拍、吐八拍）三輪，對自己說：「這份感受我看見了，它可以不是我的。」",
    },
    "spleen": {
        "en": "Spleen", "zh": "直覺中心", "body": "脾、淋巴、免疫系統",
        "defined": "你有穩定的直覺與健康感，安全感來自當下的身體知覺。",
        "open": "你對別人的恐懼與健康很敏感，智慧在於放下對你不好的人事物。",
        "not_self": ("holding on to what's not good for you", "我是不是抓著對我不好的東西不放？"),
        "practice": "雙手輕拍兩側腋下與鼠蹊（淋巴區）各十下，感受身體醒過來。",
    },
    "root": {
        "en": "Root", "zh": "根部中心", "body": "腎上腺、尾椎、骨盆底",
        "defined": "你有穩定的節奏面對壓力，壓力是燃料。",
        "open": "你會放大環境的催促感，想「趕快做完好擺脫壓力」。智慧在於：壓力不是你的，事情不必現在就完成。",
        "not_self": ("hurrying to be free of pressure", "我是不是為了擺脫壓力而在趕？"),
        "practice": "雙腳平踩地面，感受腳底的重量，慢慢數十個呼吸，讓骨盆底放鬆——你有的是時間。",
    },
}
CENTER_ORDER = ["head", "ajna", "throat", "g", "heart", "sacral", "solar", "spleen", "root"]

# 一句話提醒（生成計劃表用）——空白中心被流日放大的那天，給自己的話
CENTER_REMINDER = {
    "head": "不必回答每一個問題", "ajna": "不確定也沒關係", "throat": "等被問到再開口",
    "g": "地方對了，人就對了", "heart": "你不需要證明什麼", "sacral": "夠了就停",
    "solar": "那份情緒可以不是你的", "spleen": "放下不適合的", "root": "不必趕，時間夠",
}

# ---- Gates：英文 keynote（短名）＋中文＋自寫的具象意象 -----------------------------------
GATES = {
    1: ("Self-Expression", "自我表達", "一筆屬於你的筆觸，不必像任何人"),
    2: ("The Direction of the Self", "自我方向", "方向盤握在內在的知曉裡"),
    3: ("Ordering", "秩序", "春芽破土前的混亂，正在排出新秩序"),
    4: ("Formulization", "公式化", "腦中把答案寫成一道公式"),
    5: ("Fixed Rhythms", "固定節奏", "每天同一時間泡的那杯茶"),
    6: ("Friction", "摩擦", "兩塊石頭摩擦出的溫度，也是親密的前奏"),
    7: ("The Role of the Self", "自我角色", "站在隊伍前方指路的人"),
    8: ("Contribution", "貢獻", "把你獨特的東西放到大家面前"),
    9: ("Focus", "專注", "放大鏡下聚焦的一個細節"),
    10: ("Behavior of the Self", "自我行為", "愛自己的步伐，走路的樣子就是答案"),
    11: ("Ideas", "想法", "腦中一閃而過的畫面，值得說成故事"),
    12: ("Caution", "謹慎", "開口前的那一口氣，讓話語有分量"),
    13: ("The Listener", "聆聽者", "一個讓人願意說出祕密的位置"),
    14: ("Power Skills", "力量技能", "手上握著能讓事情成真的資源"),
    15: ("Extremes", "極端", "在快與慢之間擺盪，本身就是節奏"),
    16: ("Skills", "技能", "反覆練習後指尖的熟練與熱情"),
    17: ("Opinions", "觀點", "一張整理過的地圖，給問路的人"),
    18: ("Correction", "修正", "看見可以更好的地方，溫柔地修"),
    19: ("Wanting", "需要", "感受到彼此的需要，讓人靠近"),
    20: ("The Now", "當下", "此刻、這裡，說出現在就做得到的事"),
    21: ("The Hunter/Huntress", "獵人", "握緊屬於自己的那片領域"),
    22: ("Openness", "開放", "情緒的優雅，讓人放下戒心"),
    23: ("Assimilation", "同化", "把複雜的洞見說成簡單的一句話"),
    24: ("Rationalization", "合理化", "同一個念頭反覆迴旋，直到豁然開朗"),
    25: ("The Spirit of the Self", "自我精神", "像孩子一樣無條件的愛"),
    26: ("The Egoist", "利己者", "把好東西說得讓人想要的本事"),
    27: ("Caring", "照顧", "一碗熱湯，先餵飽自己再餵飽別人"),
    28: ("The Game Player", "玩家", "找到值得奮鬥的意義"),
    29: ("Perseverance", "堅持", "說了「要」之後全心投入"),
    30: ("Recognition of Feelings", "感受的辨識", "心中燃起的渴望之火"),
    31: ("Influence", "影響力", "被選出來說話的人"),
    32: ("Continuity", "延續", "辨認什麼值得留下來、長久下去"),
    33: ("Privacy", "隱私", "退一步回到自己的房間，記住發生過的事"),
    34: ("Power", "力量", "滿電的電池，用在回應上最有力"),
    35: ("Change", "變化", "對新體驗的渴望，換一條路走走看"),
    36: ("Crisis", "危機", "穿過黑暗後學到的經驗"),
    37: ("Friendship", "友誼", "一張大家一起吃飯的餐桌"),
    38: ("The Fighter", "戰士", "為值得的事站出來"),
    39: ("Provocation", "激發", "輕輕戳一下，讓沉睡的精神醒來"),
    40: ("Aloneness", "獨處", "完成工作後關上門的休息"),
    41: ("Contraction", "收縮", "新循環開始前的那一口吸氣"),
    42: ("Growth", "成長", "把開始的事好好走到完成"),
    43: ("Insight", "洞見", "突然知道了，說不出為什麼"),
    44: ("Alertness", "警覺", "從過去的模式嗅出未來"),
    45: ("The Gatherer", "聚集者", "把資源與人聚在一起的國王與女王"),
    46: ("Determination of the Self", "自我決心", "在身體裡、在對的時間出現在對的地方"),
    47: ("Realization", "領悟", "雜亂的過去突然排出意義"),
    48: ("Depth", "深度", "一口很深的井，越往下越清澈"),
    49: ("Principles", "原則", "為了更好的規則，願意換掉舊的"),
    50: ("Values", "價值", "守護群體的那口鼎"),
    51: ("Shock", "震撼", "一記雷聲把你叫醒"),
    52: ("Inaction", "靜止", "山一樣的安定，專注從停下來開始"),
    53: ("Beginnings", "開始", "每一個新開始的那股推力"),
    54: ("Ambition", "企圖心", "往上爬的動力，帶著整個家族一起"),
    55: ("Spirit", "精神", "杯子半空或半滿，都是同一杯豐盛"),
    56: ("Stimulation", "刺激", "旅人帶回來的故事"),
    57: ("Intuitive Clarity", "直覺清晰", "在耳邊響起的那一聲提醒"),
    58: ("Vitality", "活力", "想讓生活更好的那股喜悅"),
    59: ("Sexuality", "親密", "打破隔閡、貼近彼此的能量"),
    60: ("Acceptance", "接納", "在限制中找到突變的縫隙"),
    61: ("Inner Truth", "內在真理", "想知道「為什麼」的那份神祕壓力"),
    62: ("Details", "細節", "把事實一一命名"),
    63: ("Doubt", "懷疑", "健康的疑問，讓答案更可靠"),
    64: ("Confusion", "困惑", "畫面紛亂之前，答案正在成形"),
}
assert sorted(GATES) == list(range(1, 65))

# ---- Channels：英文名＋中文＋自寫一句 -----------------------------------------------------
CHANNELS = {
    (1, 8): ("Inspiration", "靈感", "用你的方式表達，就是給世界的貢獻。"),
    (2, 14): ("The Beat", "脈動", "資源與方向對齊，你知道該往哪裡投入。"),
    (3, 60): ("Mutation", "突變", "在限制中醞釀改變，時候到了就會脈動。"),
    (4, 63): ("Logic", "邏輯", "懷疑引出公式，答案經得起檢驗。"),
    (5, 15): ("Rhythm", "節奏", "跟隨自然的節奏，生活就會流動。"),
    (6, 59): ("Mating", "親密", "情感的溫度讓人靠近。"),
    (7, 31): ("The Alpha", "領導", "當被認出時，你的方向成為眾人的方向。"),
    (9, 52): ("Concentration", "專注", "靜下來，力量就能聚焦。"),
    (10, 20): ("Awakening", "覺醒", "做自己，在當下就是示範。"),
    (10, 34): ("Exploration", "探索", "跟隨自己的信念前進。"),
    (10, 57): ("Perfected Form", "完美形式", "直覺守護你活出自己的樣子。"),
    (11, 56): ("Curiosity", "好奇", "把想法說成故事，啟發他人。"),
    (12, 22): ("Openness", "開放", "在對的情緒裡，話語打動人心。"),
    (13, 33): ("The Prodigal", "浪子", "收集故事，在回顧中說出智慧。"),
    (16, 48): ("The Wavelength", "波長", "深度加上練習，成為才華。"),
    (17, 62): ("Acceptance", "接納", "把觀點整理成清楚的細節。"),
    (18, 58): ("Judgment", "批判", "想讓事情更好的熱情。"),
    (19, 49): ("Synthesis", "綜合", "感知彼此需要，建立原則。"),
    (20, 34): ("Charisma", "魅力", "忙得有力、做得有勁。"),
    (20, 57): ("The Brainwave", "腦波", "當下的直覺，立刻說出口。"),
    (21, 45): ("Money", "金錢", "管理資源，讓群體豐足。"),
    (23, 43): ("Structuring", "架構", "把獨特洞見說得讓人聽懂。"),
    (24, 61): ("Awareness", "覺察", "向內探問，直到領悟降臨。"),
    (25, 51): ("Initiation", "發起", "勇於跳進未知，帶回精神上的領悟。"),
    (26, 44): ("Surrender", "臣服", "從過去的模式中傳遞價值。"),
    (27, 50): ("Preservation", "守護", "照顧與價值，守護所愛的人。"),
    (28, 38): ("Struggle", "掙扎", "為有意義的事奮鬥。"),
    (29, 46): ("Discovery", "發現", "全心投入，在經驗中發現。"),
    (30, 41): ("Recognition", "辨識", "夢想與渴望開啟新體驗。"),
    (32, 54): ("Transformation", "轉化", "企圖心帶來蛻變。"),
    (34, 57): ("Power", "力量", "直覺加上力量，在當下保護自己、立即回應。"),
    (35, 36): ("Transitoriness", "無常", "經驗累積成智慧。"),
    (37, 40): ("Community", "社群", "付出與照顧之間的約定。"),
    (39, 55): ("Emoting", "情緒", "情緒的起伏裡藏著豐盛的精神。"),
    (42, 53): ("Maturation", "成熟", "開始了，就好好走完一個循環。"),
    (47, 64): ("Abstraction", "抽象", "紛亂的畫面終將排出意義。"),
}

BODY_ZH = {
    "sun": "太陽", "earth": "地球", "north_node": "北交點", "south_node": "南交點",
    "moon": "月亮", "mercury": "水星", "venus": "金星", "mars": "火星",
    "jupiter": "木星", "saturn": "土星", "uranus": "天王星", "neptune": "海王星",
    "pluto": "冥王星",
}
# (No planet glyphs: ☊☋☽☿♃♄♅♆♇ are absent from the bundled Noto TC subset —
#  verified by cmap scan 2026-11-29; names are rendered in Chinese instead.)

# 每日收尾——把決定交還給讀者的權威（不給指令）
CLOSING = "這份報告只是一面鏡子。今天真正的答案，在你的身體裡。"


def gate_term(g):
    en, zh, _ = GATES[g]
    return f"{g} {term(en, zh)}"


def channel_term(ch):
    en, zh, _ = CHANNELS[tuple(ch)]
    return f"{ch[0]}-{ch[1]} {term('Channel of ' + en, zh + '通道')}"


def center_term(c):
    return term(CENTERS[c]["en"], CENTERS[c]["zh"])
