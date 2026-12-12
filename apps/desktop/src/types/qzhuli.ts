/**
 * Qzhuli QR bind types (hermes-dev: desktop 设置界面入口，插件平台 qzhuli)
 *
 * Split out of `types/hermes.ts` because that module sits at its FILE_LINES cap; these
 * two responses are the only Qzhuli-specific shapes and nothing else here needs them.
 */

export interface QzhuliBindStartResponse {
  bind_key: string
  environment: string
  qr_payload: string
}

export type QzhuliBindStatusResponse =
  | { bind_token: string; cid: string; conversation_id: string; status: 'bound' }
  | { status: 'pending' }
