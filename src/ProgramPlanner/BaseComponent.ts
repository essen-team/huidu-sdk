import createGuid from "../helpers/CreateGUID.js";

/**
 * ベースコンポーネント抽象クラス
 * すべての表示コンポーネント（テキスト、画像、ビデオなど）の基底クラスです。
 * 表示領域の座標とサイズ、透明度などの共通プロパティを定義します。
 */
abstract class BaseComponent {
	/** コンポーネントの種類（派生クラスで定義） */
	abstract type: string;
	/** 表示領域の左上X座標（ピクセル） */
	x:number;
	/** 表示領域の左上Y座標（ピクセル） */
	y:number;
	/** 表示領域の幅（ピクセル） */
	width:number;
	/** 表示領域の高さ（ピクセル） */
	height:number;
	/** 透明度（0-100、100が完全不透明） */
	alpha:number;

	/** コンポーネントを一意に識別するGUID */
	guid:string;

	/**
	 * ベースコンポーネントを初期化します
	 * @param x - 表示領域の左上X座標
	 * @param y - 表示領域の左上Y座標
	 * @param width - 表示領域の幅
	 * @param height - 表示領域の高さ
	 * @param alpha - 透明度（0-100）
	 * @param guid - オプション：既存のGUID。未指定の場合は自動生成されます
	 */
	constructor (x:number, y:number, width:number, height:number, alpha:number, guid?: string) {
		this.x = x;
		this.y = y;
		this.width = width;
		this.height = height;
		this.alpha = alpha;

		if(typeof guid == undefined || !guid) {
			this.guid = createGuid();
		}
		else
		{
			this.guid = guid;
		}
	}

	/**
	 * コンポーネントをデバイス送信用の形式に変換します
	 * 派生クラスで実装する必要があります
	 * @returns デバイスに送信可能な形式のオブジェクト
	 */
	abstract generate(): object
}

export default BaseComponent;