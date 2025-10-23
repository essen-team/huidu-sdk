/**
 * エラーコード列挙型
 * SDK操作で発生する可能性のあるエラーを定義します
 */
enum ErrorCode {
	/** 一般的なエラー */
	GENERIC = "GENERIC",
	/** 既に接続処理が進行中 */
	ALREADY_CONNECTING = "ALREADY_CONNECTING",
	/** 既に接続済み */
	ALREADY_CONNECTED = "ALREADY_CONNECTED",
	/** デバイスに接続されていない */
	NOT_CONNECTED = "NOT_CONNECTED",
	/** ファイルが見つからない */
	FILE_NOT_FOUND = "FILE_NOT_FOUND",
	/** ファイルが既に存在する */
	FILE_ALREADY_EXISTS = "FILE_ALREADY_EXISTS",
	/** ファイル名が無効 */
	INVALID_FILENAME = "INVALID_FILENAME",
	/** ファイル形式が無効 */
	INVALID_FILETYPE = "INVALID_FILETYPE",
	/** リクエストが保留中 */
	REQUEST_PENDING = "REQUEST_PENDING",
	/** 引数が無効 */
	ARGUMENT_INVALID = "ARGUMENT_INVALID",
	/** デバイスがビジー状態 */
	BUSY = "BUSY",
	/** コンポーネントキーが既に存在する */
	COMPONENT_KEY_EXISTS = "COMPONENT_KEY_EXISTS",
	/** コンポーネントキーが無効 */
	INVALID_COMPONENT_KEY = "INVALID_COMPONENT_KEY",
	/** 応答タイムアウト */
	RESPONSE_TIMEOUT = "RESPONSE_TIMEOUT",
	/** 既に切断されている */
	ALREADY_DISCONNECTED = "ALREADY_DISCONNECTED"
}

/**
 * 成功コード列挙型
 * SDK操作の成功を示すコードを定義します
 */
enum SuccessCode {
	/** 操作成功 */
	OK = "OK",
	/** ファイル転送成功 */
	FILE_TRANSFER_OK = "FILE_TRANSFER_OK",
}

export {ErrorCode, SuccessCode};