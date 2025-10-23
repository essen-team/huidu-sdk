import BaseComponent from "./BaseComponent.js";

/**
 * 画像データの型定義
 * ファイル名は必須、MD5ハッシュはオプションです
 */
type TImage = { name: string, md5?: string };

/**
 * 画像コンポーネントクラス
 * LED表示装置に画像を表示するためのコンポーネントです。
 * デバイスに事前にアップロードされた画像ファイルを参照して表示します。
 */
class ImageComponent extends BaseComponent {
	/** コンポーネントタイプ識別子 */
	readonly type = "image";

	/** 画像ファイル名 */
	name: string;
	/** 画像ファイルのMD5ハッシュ（オプション、ファイルの整合性確認に使用） */
	md5?: string;

	/**
	 * 画像コンポーネントを作成します
	 * @param x - 表示領域の左上X座標
	 * @param y - 表示領域の左上Y座標
	 * @param width - 表示領域の幅
	 * @param height - 表示領域の高さ
	 * @param alpha - 透明度（0-100）
	 * @param image - 画像情報（ファイル名とオプションでMD5ハッシュ）
	 * @param guid - オプション：既存のGUID
	 * @throws ファイル名が未定義の場合はエラーをスロー
	 */
	constructor(x: number, y: number, width: number, height: number, alpha: number, image: TImage, guid?: string) {
		super(x, y, width, height, alpha, guid);

		if (image.name === undefined) {
			throw new Error("Component need either name or md5 hash of image!");
		}

		this.name = image.name;
		this.md5 = image.md5;
	}

	/**
	 * 表示する画像を変更します
	 * @param image - 新しい画像情報（ファイル名とオプションでMD5ハッシュ）
	 * @throws ファイル名が未定義の場合はエラーをスロー
	 */
	setImage = (image: TImage) => {
		if (image.name === undefined) {
			throw new Error("Component need either name or md5 hash of image!");
		}

		this.name = image.name;
		this.md5 = image.md5;
	};

	/**
	 * 画像コンポーネントをデバイス送信用のXML形式に変換します
	 * @returns デバイスに送信可能な形式のオブジェクト
	 */
	generate = (): object => ({
		"@_alpha": this.alpha,
		"@_guid": this.guid,
		"rectangle": {
			"@_x": this.x,
			"@_height": this.height,
			"@_width": this.width,
			"@_y": this.y
		},
		"resources": {
			"image": {
				"@_guid": this.guid + "Image",
				"@_fit": "fill",
				"file": {
					"@_name": this.name,
					...(this.md5 && { "@_md5": this.md5 }),
				}
			}
		}
	});
}

export default ImageComponent;