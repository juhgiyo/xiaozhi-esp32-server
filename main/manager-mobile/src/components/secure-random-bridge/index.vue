<script lang="ts">
import { defineComponent } from 'vue'
// #ifdef APP-PLUS
import { ensureSecureRandomReady, registerRandomBridge, unregisterRandomBridge } from '@/utils/secure-random'
// #endif

interface BridgeItem {
  length: number
  resolve: (bytes: number[]) => void
  reject: (err: Error) => void
}

/**
 * Only for the app (mounted in pages under #ifdef APP-PLUS):
 * the logic layer has no Web Crypto, so renderjs calls
 * crypto.getRandomValues in the WebView of the view layer and returns the result with callMethod. It is registered as the random source of secure-random.
 */
export default defineComponent({
  data() {
    return {
      /** A change triggers renderjs to get random values (always a new object reference, so that the prop change is noticed) */
      bridgeRequest: null as { id: number, length: number } | null,
      // Only for type checks: uni-app handles the renderjs module binding at compile time, and it is not read at runtime
      secureRandomRenderer: { onPropChange: () => {} } as { onPropChange: (...args: any[]) => void },
      seq: 0,
      queue: [] as BridgeItem[],
      sending: false,
      currentId: 0,
      timeoutTimer: undefined as ReturnType<typeof setTimeout> | undefined,
      provider: undefined as ((length: number) => Promise<Uint8Array>) | undefined,
    }
  },
  mounted() {
    // #ifdef APP-PLUS
    this.provider = (length: number) =>
      this.requestBytes(length).then(bytes => new Uint8Array(bytes))
    registerRandomBridge(this.provider)
    ensureSecureRandomReady().catch((e: Error) => {
      console.warn('[secure-random] Failed to preload random values in the app', e)
    })
    // #endif
  },
  beforeUnmount() {
    // #ifdef APP-PLUS
    // Reject the queued items and unregister. Otherwise pending promises never settle after the component is destroyed, and readyPromise deadlocks
    if (this.provider)
      unregisterRandomBridge(this.provider)
    for (const item of this.queue)
      item.reject(new Error('The secure-random-bridge component was unmounted, so the random number request was aborted'))
    this.queue = []
    this.sending = false
    // #endif
    clearTimeout(this.timeoutTimer)
  },
  methods: {
    requestBytes(length: number): Promise<number[]> {
      return new Promise((resolve, reject) => {
        this.queue.push({ length, resolve, reject })
        this.pump()
      })
    },
    /** Send one request at a time: if the prop changes too fast, the view layer can miss states in between */
    pump() {
      if (this.sending || this.queue.length === 0)
        return
      this.sending = true
      const item = this.queue[0]
      this.currentId = ++this.seq
      this.bridgeRequest = { id: this.currentId, length: item.length }
      // Timeout: if the view layer does not respond, fail closed with an error, so that the login does not hang forever
      clearTimeout(this.timeoutTimer)
      this.timeoutTimer = setTimeout(() => {
        this.onRandomResult({ id: this.currentId, error: 'The renderjs random number request timed out' })
      }, 5000)
    },
    /** renderjs returns the result (or error) with callMethod */
    onRandomResult(res: { id: number, bytes?: number[], error?: string }) {
      if (res.id !== this.currentId)
        return
      clearTimeout(this.timeoutTimer)
      const item = this.queue.shift()
      this.sending = false
      if (item) {
        if (res.error)
          item.reject(new Error(res.error))
        else
          item.resolve(res.bytes || [])
      }
      this.pump()
    },
  },
})
</script>

<script module="secureRandomRenderer" lang="renderjs">
// View layer (WebView): can access crypto.getRandomValues
export default {
  methods: {
    onPropChange(newVal, oldVal, ownerInstance, instance) {
      if (!newVal || !newVal.id || !newVal.length)
        return
      try {
        const cryptoObj = (typeof crypto !== 'undefined' && crypto)
          || (typeof window !== 'undefined' && window.crypto)
        if (!cryptoObj || typeof cryptoObj.getRandomValues !== 'function')
          throw new Error('The view layer has no crypto.getRandomValues')
        const bytes = new Uint8Array(newVal.length)
        cryptoObj.getRandomValues(bytes)
        ownerInstance.callMethod('onRandomResult', { id: newVal.id, bytes: Array.from(bytes) })
      }
      catch (e) {
        ownerInstance.callMethod('onRandomResult', {
          id: newVal.id,
          error: String((e && e.message) || e),
        })
      }
    },
  },
}
</script>

<template>
  <view
    class="secure-random-bridge"
    :prop="bridgeRequest"
    :change:prop="secureRandomRenderer.onPropChange"
  />
</template>

<style>
.secure-random-bridge {
  width: 0;
  height: 0;
  overflow: hidden;
}
</style>
