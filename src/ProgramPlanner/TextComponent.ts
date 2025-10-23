import BaseComponent from "./BaseComponent.js";

/**
 * テキストコンポーネントクラス
 * LED表示装置にテキストを表示するためのコンポーネントです。
 * フォント、色、配置、スクロール効果などを設定できます。
 */
class TextComponent extends BaseComponent {
	/** コンポーネントタイプ識別子 */
	readonly type = "text";

	/** 使用するフォント名 */
	font: string;
	/** 表示するテキスト */
	text:string;

	/** 単一行表示モード */
	private singleLine = false;
	/** エフェクトタイプ（0=なし、26=スライド） */
	private effectIn = 0;
	/** テキスト配置（left, center, right） */
	private justify = "left";
	/** テキスト色（16進数形式） */
	private color = "#FFFFFF";

	/**
	 * テキストコンポーネントを作成します
	 * @param x - 表示領域の左上X座標
	 * @param y - 表示領域の左上Y座標
	 * @param width - 表示領域の幅
	 * @param height - 表示領域の高さ（フォントサイズとしても使用されます）
	 * @param alpha - 透明度（0-100）
	 * @param font - 使用するフォント名
	 * @param text - 表示するテキスト
	 * @param guid - オプション：既存のGUID
	 */
	constructor(x:number, y:number, width:number, height:number, alpha:number, font: string, text:string, guid?:string) {
		super(x,y,width,height,alpha, guid);

		this.font = font;

		this.setText(text);
	}

	/**
	 * 単一行表示モードを設定します
	 * @param state - true: 単一行、false: 複数行
	 */
	setSingleLine = (state:boolean) => {
		this.singleLine = state;
	};

	/**
	 * テキストのスライド効果を設定します
	 * スライド効果を有効にすると、テキストが横にスクロールします
	 * @param state - true: スライド有効、false: スライド無効
	 */
	setSlidingText = (state: boolean) => {
		if(state) {
			this.effectIn = 26;
			this.text = this.text+"       ";
		}
		else {
			this.effectIn =0;
			this.text = this.text.trimEnd();
		}
	};

	/**
	 * テキストの配置を設定します
	 * @param justify - 配置方法（"left", "center", "right"）
	 */
	setJustify = (justify: string) => {
		this.justify = justify;
	};

	/**
	 * テキストの色を設定します
	 * @param color - 16進数形式の色コード（例: "#FF0000"）
	 */
	setColor = (color: string) => {
		this.color = color;
	};

	/**
	 * 表示するテキストを設定します
	 * テキストが表示領域の幅を超える場合、自動的にスライド効果が有効になります
	 * @param text - 表示するテキスト
	 */
	setText = (text:string) => {
		this.text = text;

		const fontWidth = 9;
		if(text.length>=(this.width/fontWidth)-1) {
			this.setSlidingText(true);
		}
		else {
			this.setSlidingText(false);
		}
	};

	/**
	 * 表示領域のサイズと位置を設定します
	 * @param x - 左上X座標
	 * @param y - 左上Y座標
	 * @param width - 幅
	 * @param height - 高さ（フォントサイズとしても使用されます）
	 */
	setSize = (x:number, y:number, width: number, height: number) => {
		this.x = x;
		this.y = y;
		this.width = width;
		this.height = height;

		this.setText(this.text);
	};

	/**
	 * 透明度を設定します
	 * @param alpha - 透明度（0-100、100が完全不透明）
	 */
	setAlpha = (alpha:number) => {
		this.alpha = alpha;
	};

	/**
	 * テキストコンポーネントをデバイス送信用のXML形式に変換します
	 * @returns デバイスに送信可能な形式のオブジェクト
	 */
	generate = ():object => {
		return {
			"@_alpha": this.alpha,
			"@_guid": this.guid,
			"rectangle": {
				"@_x": this.x,
				"@_height": this.height,
				"@_width": this.width,
				"@_y": this.y
			},
			"resources": {
				"text": {
					"@_guid": this.guid+"Text",
					"@_singleLine": this.singleLine,
					"style": {
						"@_valign": "middle",
						"@_align": this.justify,
					},
					"string": this.text,
					"font": {
						"@_name": this.font,
						"@_italic": false,
						"@_bold": false,
						"@_underline": false,
						"@_size": this.height,
						"@_color": this.color,
					},

					"effect": {
						"@_in": this.effectIn,
						"@_out": 0,
						"@_inSpeed": 4,
						"@_outSpeed": 0,
						"@_duration": 10,
					}
				}
			}
		};
	};
}

export default TextComponent;