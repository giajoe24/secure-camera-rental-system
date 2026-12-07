// お手本の資料: 「ルールを決めて、全ページをそのルールに合わせる」見本
// ルール: 形=角丸だけ / 色=赤(一番言いたいこと)・濃いグレー(見出しの帯)・グレー(補足)・黒(本文)
//         文字=3 段階(タイトル 26・本文 16・補足 12) / 文字は左揃え / タイトル=そのページで言いたいこと 1 つ
const pptxgen = require("pptxgenjs");
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625
pres.title = "お手本: セキュアカメラ貸出管理システムの開発";
const FONT = "Meiryo UI";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

const RED = "C00000", DARK = "404040", GRAY = "8C8C8C", LIGHT = "F2F2F2", BLACK = "222222", WHITE = "FFFFFF";
const BODY = 16, SMALL = 12, RADIUS = 0.1;

pres.defineSlideMaster({
  title: "CONTENT", background: { color: WHITE },
  objects: [
    { placeholder: { options: { name: "label", type: "body", x: 0.5, y: 0.22, w: 6, h: 0.3, fontSize: SMALL, color: GRAY, margin: 0 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.5, w: 9, h: 0.65, fontSize: 26, bold: true, color: BLACK, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 9.1, y: 5.25, w: 0.5, h: 0.25, fontSize: 10, color: GRAY, align: "right" },
});

let n = 0;
const id = (p) => p + (++n);
function t(s, text, o) { s.addText(text, Object.assign({ isTextBox: true, margin: 0, fontFace: FONT, fontSize: BODY, color: BLACK, valign: "top", align: "left" }, o)); }
// 角丸の箱(全ページこれだけ使う)。strong=true なら赤い枠
function box(s, x, y, w, h, strong) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: RADIUS, fill: { color: WHITE }, line: { color: strong ? RED : GRAY, width: strong ? 2 : 1 }, objectName: id("box") });
}
// 箱の上の見出しの帯(角丸)。strong=true なら赤
function band(s, x, y, w, text, strong) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.45, rectRadius: RADIUS, fill: { color: strong ? RED : DARK }, line: { color: strong ? RED : DARK }, objectName: id("band") });
  t(s, text, { x, y, w, h: 0.45, align: "center", valign: "middle", bold: true, color: WHITE });
}
function num(s, x, y, label, strong) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.42, h: 0.42, fill: { color: strong ? RED : GRAY }, line: { color: strong ? RED : GRAY }, objectName: id("num") });
  t(s, label, { x, y, w: 0.42, h: 0.42, align: "center", valign: "middle", bold: true, color: WHITE, fontSize: 14 });
}
function arrow(s, x, y, strong) {
  s.addShape(pres.shapes.CHEVRON, { x, y, w: 0.25, h: 0.4, fill: { color: strong ? RED : GRAY }, line: { color: strong ? RED : GRAY }, objectName: id("arrow") });
}
function page(label, title) {
  const s = pres.addSlide({ masterName: "CONTENT" });
  s.addText(label, { placeholder: "label" });
  s.addText(title, { placeholder: "title" });
  return s;
}

// 1. 表紙
let s = pres.addSlide();
t(s, "職場実践実習　最終報告会", { x: 0.7, y: 1.0, w: 8, h: 0.4, color: RED, bold: true });
t(s, "セキュアカメラ貸出管理システムの開発", { x: 0.7, y: 1.45, w: 8.6, h: 0.7, fontSize: 30, bold: true });
t(s, [{ text: "要旨", options: { bold: true, color: GRAY, fontSize: SMALL, breakLine: true } },
  { text: "システムの開発を通して、仕事の進め方と AI との向き合い方がどう変わったかを報告する", options: {} }],
  { x: 0.7, y: 2.5, w: 8.6, h: 0.9 });
t(s, "2026年12月9日　森 航太郎", { x: 0.7, y: 4.3, w: 6, h: 0.4, color: GRAY });
s.addNotes("森航太郎です。セキュアカメラ貸出管理システムの開発を通して、仕事の進め方と、AIとの向き合い方がどう変わったかを報告します。");

// 2. 背景
s = page("依頼の背景と個人目標", "管理者がいなくても借りられる仕組みが必要だった");
[["従来", "台帳へ手書きし、\n管理者の承認を受けて貸し出す", false],
 ["困りごと", "在宅勤務や出張で、\n管理者が不在だと借りられない", false],
 ["やりたいこと", "社員証で貸出・返却し、\n誰がいつ使ったか自動で残す", true]].forEach((b, i) => {
  const x = 0.5 + i * 3.1;
  box(s, x, 1.45, 2.8, 2.0, b[2]);
  band(s, x, 1.45, 2.8, b[0], b[2]);
  t(s, b[1], { x: x + 0.2, y: 2.05, w: 2.4, h: 1.3, valign: "middle" });
  if (i < 2) arrow(s, x + 2.83, 2.25, false);
});
box(s, 0.5, 3.75, 9.0, 1.0, false);
t(s, [{ text: "個人目標　", options: { bold: true, color: RED } },
  { text: "依頼内容を正しく理解し、自分で考えながら、実際に使えるシステムを完成させる" }],
  { x: 0.75, y: 3.75, w: 8.5, h: 1.0, valign: "middle" });
s.addNotes("前提として、社内では機密の関係で写真撮影が基本的に禁止されていて、撮影に使うカメラは厳しく管理されています。\n今は台帳に手で書き、管理者の承認を受けて貸し出しています。しかし管理者は在宅勤務や出張で不在が多く、すぐに借りられません。\nそこで、社員証で貸出・返却でき、誰がいつ使ったかが自動で残る仕組みを作ることになりました。\n私の目標は、依頼を正しく理解し、自分で考えながら、実際に使えるシステムを完成させることです。");

// 3. 依頼内容
s = page("依頼内容", "依頼は「利用者・記録・鍵の運用」の3つ");
[["利用者", ["登録された社員だけが使える", "マニュアルなしで操作できる", "借りる人の情報を画面に表示"]],
 ["記録", ["貸出・返却を自動で記録", "借りた人と返した人を分けて残す", "管理者が画面と Excel で確認"]],
 ["鍵の運用", ["鍵は棚の開け閉めのときだけ使う", "持ち歩かず、すぐロックへ戻す", "閉めたのを確かめてから完了"]]].forEach((b, i) => {
  const x = 0.5 + i * 3.1;
  box(s, x, 1.45, 2.8, 3.3, false);
  band(s, x, 1.45, 2.8, b[0], false);
  t(s, b[1].map((line, j) => ({ text: line, options: { bullet: true, breakLine: j < 2, paraSpaceAfter: 10 } })),
    { x: x + 0.15, y: 2.1, w: 2.5, h: 2.5, fontSize: 14 });
});
s.addNotes("ご依頼は大きく3つです。利用者について、記録について、鍵の運用についてです。\n特に「マニュアルなしで操作できる」と「鍵は持ち歩かない」を大事にしました。");

// 4. 作ったもの
s = page("作ったものと結果", "必須機能をすべて実装し、実機で動作を確認した");
box(s, 0.5, 1.45, 4.7, 3.3, false);
s.addImage({ path: "1_home.png", x: 0.7, y: 1.6, w: 4.3, h: 2.58, altText: "ホーム画面" });
t(s, "ラズパイ ＋ タッチ画面 ＋ カードリーダー ＋ 電気で外れるロック", { x: 0.7, y: 4.25, w: 4.3, h: 0.4, fontSize: SMALL, color: GRAY });
[["MUST の機能", "すべて実装", true], ["動作の確認", "貸出から返却まで、実機で一連の動作を確認", false], ["WANT の機能", "管理画面・履歴・延長など", false]].forEach((b, i) => {
  const y = 1.45 + i * 1.15;
  box(s, 5.5, y, 4.0, 1.0, b[2]);
  t(s, [{ text: b[0], options: { bold: true, color: b[2] ? RED : DARK, fontSize: SMALL, breakLine: true } }, { text: b[1], options: {} }],
    { x: 5.7, y, w: 3.6, h: 1.0, valign: "middle" });
});
s.addNotes("作ったのは、ラズパイにタッチ画面、カードリーダー、電気で外れるロックをつないだシステムです。\n必須の機能はすべて実装し、貸出から返却までを実機で確認しました。追加の機能として、管理画面や履歴、延長なども作りました。実機は明日触っていただけます。");

// 5. 工夫
s = page("工夫したこと", "記録の確実さと安全を最優先にした");
[["記録を確実に", "ロックが閉まったのを確かめてから「完了」。記録は足すだけで消さない", true],
 ["迷わない画面", "大きいボタン、短い案内、今どの手順かを表示", false],
 ["問題時は安全側へ", "記録できなければ解錠しない。停電でもロックは閉まったまま", false]].forEach((b, i) => {
  const x = 0.5 + i * 3.1;
  box(s, x, 1.45, 2.8, 3.3, b[2]);
  num(s, x + 0.2, 1.65, String(i + 1), b[2]);
  t(s, b[0], { x: x + 0.75, y: 1.65, w: 1.95, h: 0.42, bold: true, valign: "middle" });
  t(s, b[1], { x: x + 0.2, y: 2.35, w: 2.4, h: 2.2, fontSize: 14 });
});
s.addNotes("工夫したことは3つです。一番大事にしたのは記録の確実さで、ロックが閉まったのを確かめてから完了にしています。\nまた、迷わない画面にすることと、問題が起きたら安全な方に倒すことを意識しました。");

// 6. 苦労
s = page("最も苦労したこと", "思い込まず、1つずつ確かめて原因を見つけた");
[["現象", "管理者画面へ入るときだけ、ブザーが「ミリッ」と短く鳴る"],
 ["最初の予想", "音量や BEEP_MS の設定が原因だと考え、500ms に変更"],
 ["確認", "鳴っている時間と、画面が切りかわる処理を 1 つずつ確認"],
 ["原因と対応", "次の画面を作る処理がブザーを邪魔していた。別スレッドで鳴らす方式へ変更"]].forEach((b, i) => {
  const y = 1.4 + i * 0.85, strong = i === 3;
  box(s, 0.5, y, 9.0, 0.72, strong);
  num(s, 0.7, y + 0.15, String(i + 1), strong);
  t(s, b[0], { x: 1.3, y, w: 1.8, h: 0.72, bold: true, valign: "middle", color: strong ? RED : BLACK });
  t(s, b[1], { x: 3.1, y, w: 6.2, h: 0.72, valign: "middle", fontSize: 14 });
});
s.addNotes("一番苦労したのは、管理者画面に入るときだけブザーが短く鳴る問題です。\n最初は音量や鳴らす長さの設定が原因だと思い、長さを変えましたが直りませんでした。\nそこで鳴っている時間と、画面が切りかわる処理を1つずつ確かめ、次の画面を作る処理がブザーを邪魔していると分かりました。\n思い込まずに、1つずつ確かめることの大切さを学びました。");

// 7. 経験
s = page("成長につながった経験", "3つの経験が、進め方を変えるきっかけになった");
[["顧客が理解できる言葉に合わせる", "自分にはわかる「ラズパイ」「CSV」などが伝わらないことがある"],
 ["公開範囲と認証の重要性を知った", "PC へ記録を渡す機能に弱いところがあり、知識不足に気づいた"],
 ["中間報告で早めに確認した", "自分では気づけなかった使いにくさを指摘してもらった"]].forEach((b, i) => {
  const y = 1.45 + i * 1.12;
  box(s, 0.5, y, 9.0, 0.95, false);
  num(s, 0.7, y + 0.26, String(i + 1), false);
  t(s, b[0], { x: 1.3, y, w: 3.6, h: 0.95, bold: true, valign: "middle" });
  t(s, b[1], { x: 5.0, y, w: 4.3, h: 0.95, valign: "middle", fontSize: 14 });
});
s.addNotes("進め方が変わるきっかけになった経験が3つあります。\n1つ目は言葉です。自分には当たり前の言葉が、お客様には伝わりませんでした。\n2つ目は、PCに記録を渡す機能で、公開範囲や認証の弱さを指摘され、知識不足に気づいたことです。\n3つ目は、中間報告で早めに見てもらい、自分では気づけない使いにくさを指摘してもらえたことです。");

// 8. 進め方
s = page("実習を通して変わった仕事の進め方", "相手の目的から考えて、早めに確かめるようになった");
[["自分の理解できる言葉で資料作成", "使う人の立場に合わせた言葉を使う"],
 ["実現方法まで顧客に質問する", "WHY を確認し、HOW を提案する"],
 ["完成してから見せる", "早めに試作品を見せる"],
 ["PC での動作確認だけで、できたことにする", "実機で早く確認する"]].forEach((b, i) => {
  const y = 1.35 + i * 0.78;
  box(s, 0.5, y, 4.1, 0.64, false);
  t(s, b[0], { x: 0.7, y, w: 3.8, h: 0.64, valign: "middle", fontSize: 14, color: GRAY });
  arrow(s, 4.75, y + 0.12, true);
  box(s, 5.15, y, 4.35, 0.64, true);
  t(s, b[1], { x: 5.35, y, w: 4.0, h: 0.64, valign: "middle", bold: true });
});
t(s, "WHY：なぜ必要か、どの課題を解決したいか　／　HOW：その目的を、どの方法で実現するか", { x: 0.5, y: 4.55, w: 9.0, h: 0.3, fontSize: SMALL, color: GRAY });
s.addNotes("これらの経験から、仕事の進め方が4つ変わりました。\n左が前の進め方、右が今の進め方です。特に、お客様に方法を聞くのではなく、なぜ必要かを確かめて、方法は自分から提案するようにしました。");

// 9. AI
s = page("AI との向き合い方", "AI に任せる側から、AI を使って判断する側へ");
[["前", "コードや資料を AI に頼り、自分で説明できないところがあった", false],
 ["きっかけ", "公開範囲や認証の弱さを、自分では判断できなかった", false],
 ["今", "WHY と設計は自分で決め、AI には相談する。答えは理由を説明できるまで使わない", true]].forEach((b, i) => {
  const x = 0.5 + i * 3.1;
  box(s, x, 1.45, 2.8, 2.65, b[2]);
  band(s, x, 1.45, 2.8, b[0], b[2]);
  t(s, b[1], { x: x + 0.2, y: 2.05, w: 2.4, h: 1.95, fontSize: 14 });
  if (i < 2) arrow(s, x + 2.83, 2.55, i === 1);
});
t(s, "※ 内容は例。自分の経験と言葉で書きかえる", { x: 0.5, y: 4.3, w: 9.0, h: 0.3, fontSize: SMALL, color: GRAY });
s.addNotes("【自分の言葉で】最初は、コードや資料をAIに頼りきりで、自分で説明できないところがありました。\nきっかけは、PCに記録を渡す機能で公開範囲や認証について指摘を受け、AIが作ったものの良し悪しを自分で判断できなかったことです。\n今は、なぜ必要か、どう作るかは自分で決めて、AIには相談するようにしています。AIの答えは、自分で理由を説明できるまで使いません。小さな修正は、手順だけ聞いて自分で直しています。");

// 10. 今後
s = page("今後に向けて", "基礎を固めて、AI の答えを判断できる人になる");
[["次の実習で生かしたいこと", ["WHY を確認し、HOW を自分から提案する", "作り込む前に、試作品を早めに見せて意見をもらう", "変える前に確認する（報告・連絡・相談）"], false],
 ["これから身につけたいこと", ["基本情報の勉強で、ネットワーク・セキュリティの基礎を固める", "作ったものを、自分の言葉で説明できるようにする", "見やすく伝わる資料を作る力"], true]].forEach((b, i) => {
  const y = 1.4 + i * 1.75;
  box(s, 0.5, y, 9.0, 1.55, b[2]);
  t(s, [{ text: b[0], options: { bold: true, color: b[2] ? RED : DARK, breakLine: true } },
    ...b[1].map((line, j) => ({ text: line, options: { bullet: true, breakLine: j < 2, fontSize: 14 } }))],
    { x: 0.75, y: y + 0.12, w: 8.5, h: 1.35 });
});
s.addNotes("次の実習では、なぜ必要かを確かめて方法を自分から提案すること、早めに見せること、変える前に確認することを生かします。\nそして基本情報の勉強で土台を作り、AIの答えを自分で判断できるようになりたいです。\n以上です。ありがとうございました。");

pres.writeFile({ fileName: "お手本_最終報告.pptx" });
