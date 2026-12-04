const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, HeadingLevel, AlignmentType,
  WidthType, ShadingType, BorderStyle, LevelFormat, PageBreak, TableOfContents, Footer, PageNumber, Header,
} = require("docx");

const FONT = "游ゴシック";
const NAVY = "1F3A4D";
const PAGE_W = 9638; // A4 幅 11906 - 余白 1134*2(2cm)
const sizeOf = (f) => { const b = fs.readFileSync(f); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };

const p = (text, o = {}) => new Paragraph({ spacing: { after: 100, line: 300 }, ...o, children: runs(text, o.run) });
function runs(text, style = {}) {
  // **太字** を使える
  return String(text).split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((t) =>
    t.startsWith("**") ? new TextRun({ text: t.slice(2, -2), bold: true, ...style }) : new TextRun({ text: t, ...style }));
}
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const bullet = (t) => new Paragraph({ numbering: { reference: "bul", level: 0 }, spacing: { after: 60, line: 290 }, children: runs(t) });
let inst = 0;
const steps = (items) => { inst++; return items.map((t) => new Paragraph({ numbering: { reference: "proc", level: 0, instance: inst }, spacing: { after: 60, line: 290 }, children: runs(t) })); };
const pageBreak = () => new Paragraph({ children: [new PageBreak()] });
const code = (lines) => lines.map((l, i) => new Paragraph({
  spacing: { after: 0, line: 260 }, shading: { type: ShadingType.CLEAR, fill: "F3F5F7" },
  indent: { left: 200, right: 200 },
  children: [new TextRun({ text: l === "" ? " " : l, font: "MS Gothic", size: 18 })],
}));
const caption = (t) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: t, size: 18, color: "555555" })] });
function image(file, widthDxa, alt) {
  const s = sizeOf(file);
  const wpx = Math.round(widthDxa / 15);
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [new ImageRun({
    type: "png", data: fs.readFileSync(file), transformation: { width: wpx, height: Math.round(wpx * s.h / s.w) },
    altText: { title: alt, description: alt, name: alt } })] });
}

const border = { style: BorderStyle.SINGLE, size: 4, color: "B8C4CE" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(headers, rows, widths) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (t, i, head) => new TableCell({
    borders, width: { size: widths[i], type: WidthType.DXA },
    shading: head ? { type: ShadingType.CLEAR, fill: "DCE6EC" } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: String(t).split("\n").map((line) => new Paragraph({ spacing: { after: 0, line: 270 },
      children: runs(line, head ? { bold: true, size: 19 } : { size: 19 }) })),
  });
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: headers.map((h, i) => cell(h, i, true)) }),
      ...rows.map((r) => new TableRow({ children: r.map((c, i) => cell(c, i, false)) }))],
  });
}
const gap = () => new Paragraph({ spacing: { after: 120 }, children: [] });
function shots(pairs) {
  // 画面のスクショを 2 枚ずつ横に並べる
  const out = [];
  const w = Math.floor(PAGE_W / 2);
  for (let i = 0; i < pairs.length; i += 2) {
    const row = pairs.slice(i, i + 2);
    out.push(new Table({ width: { size: PAGE_W, type: WidthType.DXA }, columnWidths: [w, PAGE_W - w],
      borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE },
        right: { style: BorderStyle.NONE }, insideHorizontal: { style: BorderStyle.NONE }, insideVertical: { style: BorderStyle.NONE } },
      rows: [new TableRow({ children: [0, 1].map((j) => new TableCell({
        width: { size: j ? PAGE_W - w : w, type: WidthType.DXA },
        borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
        margins: { left: 60, right: 60 },
        children: row[j] ? [image(row[j][0], w - 200, row[j][1]), caption(row[j][1])] : [new Paragraph("")],
      })) })] }));
  }
  return out;
}

// ---------------- 本文 ----------------
const body = [];
const add = (...xs) => xs.flat().forEach((x) => body.push(x));

// 表紙など
// 「ここに入力してください」の欄(黄色)
const todo = (t) => new Paragraph({ spacing: { before: 60, after: 120, line: 290 },
  shading: { type: ShadingType.CLEAR, fill: "FFF4C2" },
  border: { left: { style: BorderStyle.SINGLE, size: 18, color: "C8892B", space: 6 } },
  children: [new TextRun({ text: "【ここに入力してください】", bold: true, color: "8A5A00" }), ...runs(t)] });
const note = (t) => p("※ " + t, { run: { size: 19, color: "555555" } });

add(
  new Paragraph({ spacing: { before: 2400, after: 200 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "セキュアカメラ貸出システム", size: 52, bold: true, color: NAVY })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1600 },
    children: [new TextRun({ text: "利用・運用手順書", size: 40, bold: true, color: NAVY })] }),
  table(["項目", "内容"], [
    ["版", "1.0"],
    ["作成日", "2026年12月4日"],
    ["提出先", "○○○○ 様"],
    ["作成者", "○○○○"],
  ], [2400, 4800]),
  pageBreak(),
);

add(
  h1("この手順書について"),
  p("セキュアカメラ貸出システムを**使う人**と、**管理・運用する人**のための手順書です。"
    + "仕組みや作りの詳しいことは「仕様書」を見てください。"),
  table(["章", "内容", "読む人"], [
    ["1", "はじめに(このシステムでできること・各部の名前)", "全員"],
    ["2", "利用者の手順(借りる・返す・延長・登録の申請)", "利用者"],
    ["3", "管理者の手順(管理画面の入り方と各メニュー)", "管理者"],
    ["4", "運用の手順(起動・終了・バックアップ・設定の変更)", "運用担当者"],
    ["5", "困ったとき(画面の警告とその対応)", "全員"],
    ["6", "連絡先", "全員"],
  ], [900, 6200, 2538]),
  p("黄色の欄「【ここに入力してください】」は、運用で決めることです。運用を始める前に埋めてください。"),
  pageBreak(),

  h1("1. はじめに"),
  h2("1.1 このシステムでできること"),
  p("カメラは鍵の掛かった棚に入っています。その鍵は、このシステムのロックの中にあります。"
    + "社員証をかざすとロックが外れて鍵を取り出せ、**誰が・いつ借りて・いつ返したか**が自動で記録されます。"
    + "管理者がその場にいなくても借りられ、台帳への記入も要りません。"),
  bullet("使えるのは、登録された社員だけです。"),
  bullet("借りた本人でなくても、登録された社員なら返却・延長ができます(誰が操作したかも記録されます)。"),
  bullet("**鍵は棚の出し入れのときだけ使い、すぐロックに戻します。**持ち歩かないでください。"),
  h2("1.2 各部の名前"),
  table(["名前", "場所・役目"], [
    ["画面(タッチパネル)", "7 インチ。指で押して操作します"],
    ["カードリーダー", "社員証をかざすところ"],
    ["ロック", "鍵が入っている箱のロック(電気で外れます)。閉めると施錠されます"],
    ["鍵", "カメラが入った棚の鍵"],
    ["ブザー", "社員証を読んだとき「ピッ」。閉め忘れ・期限切れ・こじ開けで鳴ります"],
  ], [2600, 7038]),
  todo("棚とシステムの置き場所(例:○階 ○○室の棚の上)"),
  h2("1.3 ホーム画面"),
  p("ふだんはホーム画面が出ています。上に今の状態(「貸出可能」「貸出中」など)が文字で出ます。"),
  image("1_home.png", 6000, "ホーム画面"), caption("ホーム画面(貸出可能のとき)"),
  pageBreak(),

  h1("2. 利用者の手順"),
  h2("2.1 カメラを借りる"),
  ...steps([
    "ホーム画面で「**カメラを借りる**」を押す。",
    "カードリーダーに**社員証をかざす**(「ピッ」と鳴ります)。",
    "**貸出時間**を選ぶ(15分・30分・1時間・2時間・4時間・8時間)。日をまたぐときは「その他(日をまたぐ)」で返却日時を選ぶ(最長 31 日)。「OK」を押す。",
    "確認画面で内容を確かめて「**借りる**」を押す。**ロックが勢いよく外れるので、中の物の飛び出しに注意してください。**",
    "ロックを開けて鍵を取り出し、棚を開けてカメラを出す。",
    "**すぐに鍵を戻して、ロックを閉める。**閉まると「完了」になり、記録されます。",
  ]),
  shots([["4_confirm.png", "確認画面"], ["5_unlock.png", "ロックが外れた画面"]]),
  note("「借りる」を押してから 30 秒以内にロックを開けないと、取り消しになります(記録も「取り消し」になります)。"),
  note("ロックを開けたまま 60 秒たつと、警告とブザーで知らせます。閉めると止まります。"),
  note("途中でやめるときは「戻る」を押します。ロックが外れたあとは、閉めるまで戻れません。"),
  h2("2.2 カメラを返す"),
  ...steps([
    "ホーム画面で「**カメラを返す**」を押す。",
    "**社員証をかざす**(借りた本人でなくても返せます)。",
    "確認画面で、借りた人・貸出日時・返却予定を確かめて「**返す**」を押す。",
    "ロックを開けて鍵を取り出し、カメラを棚に戻して鍵を掛ける。",
    "**すぐに鍵を戻して、ロックを閉める。**閉まると「完了」になります。",
  ]),
  note("返却予定を過ぎていたときは、完了画面に「○分 遅れての返却でした」と出ます。"),
  h2("2.3 返却予定を延ばす(延長)"),
  ...steps([
    "貸出中のとき、ホーム画面の「**延長する**」を押す。",
    "**社員証をかざす**(登録された社員なら、借りた本人でなくても延ばせます)。",
    "延ばす時間を選ぶ(15分・30分・1時間・2時間)。",
  ]),
  note("返却予定を過ぎてから延ばすときは、「今」から延びます。"),
  h2("2.4 利用の登録を申請する(はじめて使うとき)"),
  ...steps([
    "まだ登録されていない社員証をかざすと「登録されていない社員証です」と出る。",
    "「**利用登録を申請する**」を押す。",
    "画面のキーボードで、社員番号・氏名(ローマ字)・部署を入れて「**申請する**」を押す。",
    "管理者が承認すると、その社員証で使えるようになる。",
  ]),
  todo("申請したあと、管理者にどう知らせるか(例:Teams で ○○さんに連絡する)。管理者は本人と会って確かめてから承認します"),
  pageBreak(),

  h1("3. 管理者の手順"),
  h2("3.1 管理画面に入る"),
  ...steps([
    "ホーム画面の左下「**管理者**」を押す。",
    "**管理者の社員証をかざす**。",
    "**4 桁の暗証番号**を入れる。はじめての人は、ここで暗証番号を決めます(0000・1234 などのかんたんな番号は使えません)。",
  ]),
  note("暗証番号を 3 回まちがえると、その社員証では 5 分間入れなくなります。"),
  note("管理画面で 2 分間なにもしないと、ホームに戻ります。"),
  note("暗証番号を忘れたときは、ほかの管理者が「一覧」からその人の暗証番号を消します。次に入るときに決め直します。"),
  h2("3.2 管理メニュー"),
  table(["メニュー", "できること"], [
    ["登録", "利用者を登録する(社員番号・氏名・部署を入れ、社員証をかざす)"],
    ["一覧", "利用者の編集、社員証の付け替え、利用停止・再開、管理者にする・外す、暗証番号を消す"],
    ["登録の申請", "利用者からの申請を承認・却下する(本人と会って確かめてから承認)"],
    ["貸出の状態", "カメラは棚にあるのに記録が貸出中のままのとき「返却済みにする」(2 回押し)"],
    ["履歴", "貸出・返却の記録を見る。人と期間で絞り込み、Excel・CSV に保存できる"],
    ["できごと", "未登録の社員証、こじ開け、閉め忘れ、期限切れ、エラーなどの記録"],
    ["管理の記録", "管理者が・いつ・何をしたかの記録"],
    ["PC に渡す", "同じネットワーク内の PC に Excel を渡す(3.5)"],
    ["ブザーの音量", "大・中・小 を選ぶ。押すとその音量で鳴るので、その場で確かめられる"],
    ["アプリを終了", "システムを止める(2 回押し)"],
  ], [2200, 7438]),
  h2("3.3 利用者を登録する・申請を承認する"),
  ...steps([
    "管理メニューの「**登録**」を押す。",
    "社員番号・氏名(ローマ字)・部署を入れる。",
    "登録する人の**社員証をかざす**。",
  ]),
  p("申請があるときは「**登録の申請**」から、申請した本人と会って確かめたうえで「承認」を押します。"),
  note("記録がある人は削除せず「利用停止」にします。過去の記録の名前は残ります。"),
  h2("3.4 履歴を見る・保存する"),
  ...steps([
    "管理メニューの「**履歴**」を押す。",
    "「人」の一覧から人を選ぶ、期間を選ぶ、で絞り込む(打たなくてよい)。",
    "一覧は指でなぞる・▲▼・横のバーで動かせる。",
    "「**保存**」(絞り込み中は「この ○ 件を保存」)を押すと、exports フォルダに Excel と CSV ができる(絞り込み中は当てはまる分だけ)。",
  ]),
  note("全部の記録は、貸出・返却のたびに exports/rental_log.xlsx に自動で書き出されます。"),
  h2("3.5 PC に記録を渡す"),
  ...steps([
    "管理メニューの「**PC に渡す**」を押す。画面にアドレスと 4 桁の番号が出る。",
    "同じネットワーク内の PC のブラウザで、画面のアドレス(http://192.168.1.100:8000)を開く。",
    "4 桁の番号を入れて、ほしい Excel・CSV をダウンロードする。",
  ]),
  note("5 分たつか、画面を閉じると止まります。渡せるのは exports フォルダの Excel・CSV だけです。"),
  todo("PC に渡すときに使う PC と、ネットワークのつなぎ方(社内規定に合わせて)"),
  pageBreak(),

  h1("4. 運用の手順"),
  h2("4.1 起動する"),
  p("ラズパイの電源を入れると、**自動でアプリが全画面で立ち上がります**(ログインの 3 秒後)。"),
  p("手で起動するときは、端末で次を実行します。"),
  ...code(["cd ~/secure-camera-system-want9", "source .venv/bin/activate", "python main.py"]),
  todo("フォルダの名前が変わったときは、ここと自動起動の設定(~/.config/autostart の .desktop)を直す"),
  h2("4.2 終了する・再起動する"),
  bullet("アプリだけ止める:管理メニューの「アプリを終了」(2 回押し)。"),
  bullet("もう一度立ち上げる:ラズパイを再起動する(自動で立ち上がる)か、4.1 のコマンドで起動する。"),
  bullet("電源を切る:端末で sudo shutdown -h now を実行し、緑のランプが消えてから電源を抜く。"),
  note("停電などで電源が切れても、ロックは閉まったままです(外れません)。"),
  h2("4.3 記録とバックアップ"),
  table(["もの", "場所", "説明"], [
    ["記録(DB)", "data/camera_rental.sqlite3", "全部の記録。追加だけで、書き換え・削除はしない"],
    ["Excel", "exports/rental_log.xlsx", "貸出・返却のたびに作り直すコピー"],
    ["バックアップ", "backups/", "1 日 1 回、DB をコピー。31 日分残す"],
    ["動作のログ", "logs/camera_rental.log", "エラーの調査用。1MB × 5 個まで"],
  ], [1800, 3400, 4438]),
  todo("バックアップをラズパイの外(USB メモリ・PC など)にも残すか、残すならいつ・誰が"),
  h2("4.4 設定を変える"),
  p("設定は config.py にあります。変えたらアプリを起動し直します。"),
  table(["設定", "今の値", "意味"], [
    ["CARD_WAIT_SECONDS / IDLE_SECONDS", "30 秒", "社員証を待つ時間 / 操作がないとホームに戻る時間"],
    ["UNLOCK_WAIT_SECONDS", "30 秒", "ロックが外れてから開けるまでの待ち時間(実際の運用では 5 分くらいを想定)"],
    ["UNLOCKED_WARN_SECONDS", "60 秒", "開けたままで警告を出すまで"],
    ["RENTAL_MINUTES", "15〜480 分", "貸出時間の選択肢"],
    ["BUZZER_VOLUME", "大", "ブザーのはじめの音量。ふだんは管理メニュー「ブザーの音量」で変える"],
    ["BUZZER_OVERDUE_EVERY_SECONDS", "60 秒", "期限切れのときに鳴らす間隔"],
    ["USE_BUZZER / USE_ADMIN_PIN", "True", "ブザー / 管理者の暗証番号を使うか"],
  ], [3500, 1500, 4638]),
  todo("運用で使う待ち時間(UNLOCK_WAIT_SECONDS など)の値"),
  h2("4.5 機器の確認"),
  p("機器の調子がおかしいときは、アプリを止めてから次で一つずつ確かめられます。"),
  ...code(["python -m tools.check_card_reader   # カードリーダー", "python -m tools.check_lock_pulse    # ロック",
    "python -m tools.check_switch        # ロックのスイッチ", "python -m tools.check_buzzer        # ブザー"]),
  pageBreak(),

  h1("5. 困ったとき"),
  table(["画面・症状", "原因", "すること"], [
    ["「登録されていない社員証です」", "社員証が登録されていない", "「利用登録を申請する」から申請する(2.4)"],
    ["「利用停止中の社員証です」", "管理者が利用停止にしている", "管理者に連絡する"],
    ["ロックが開いたまま警告・ブザー", "閉め忘れ", "鍵を戻してロックを閉める"],
    ["「ロックが開いています」と警告・ブザーが鳴り続ける", "借りる・返すを押さずにロックが開けられた", "ロックを閉めるとホームに戻る。管理者に連絡する(「できごと」に記録される)"],
    ["ホームに黄色の枠「返却予定を ○分 過ぎています」", "返却予定を過ぎている", "返すか延長する"],
    ["カメラは棚にあるのに「貸出中」", "返却の操作がされなかった", "管理者が「貸出の状態」から返却済みにする"],
    ["「社員証を読み取れませんでした」", "かざし方、またはカードリーダーの不具合", "もう一度かざす。続くときは USB を挿し直してラズパイを再起動する"],
    ["「ロックが開きませんでした」", "ロックの配線・電源の不具合", "記録は取り消し済み。管理者に連絡する(4.5 で確認)"],
    ["「記録できませんでした」", "DB の不具合", "ロックは開いていない。続くときは管理者に連絡する"],
    ["「SD カードの空きが少なくなっています」", "空きが 500MB 未満", "古いファイルを PC に移して消す。いっぱいになると解錠しない"],
    ["画面が動かない", "アプリが止まった", "ラズパイを再起動する"],
  ], [3000, 2800, 3838]),
  todo("ロックが電気で外れないとき(故障・停電)の、鍵の取り出し方と、その権限を持つ人"),
  todo("その他、運用で起きたことと対応(運用しながら書き足す)"),

  h1("6. 連絡先"),
  table(["内容", "連絡先"], [
    ["使い方・登録の申請", "【ここに入力してください】"],
    ["故障・エラー", "【ここに入力してください】"],
    ["システムの保守", "【ここに入力してください】"],
  ], [3600, 6038]),
);
const doc = new Document({
  creator: "○○○○",
  title: "セキュアカメラ貸出システム 利用・運用手順書",
  styles: {
    default: { document: { run: { font: FONT, size: 21 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: NAVY },
        paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 22, bold: true, color: NAVY },
        paragraph: { spacing: { before: 160, after: 80 }, keepNext: true, outlineLevel: 2 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: NAVY },
        paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "・", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 420, hanging: 280 } } } }] },
    { reference: "proc", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 420, hanging: 320 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
      children: [new TextRun({ text: "セキュアカメラ貸出システム 利用・運用手順書", size: 16, color: "888888" })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], size: 18 })] })] }) },
    children: body,
  }],
});
Packer.toBuffer(doc).then((b) => fs.writeFileSync("セキュアカメラ貸出システム_利用・運用手順書.docx", b));
