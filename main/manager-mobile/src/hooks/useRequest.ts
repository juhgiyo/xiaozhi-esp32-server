import type { Ref } from 'vue'

interface IUseRequestOptions<T> {
  /** Whether to run immediately */
  immediate?: boolean
  /** Initial data */
  initialData?: T
}

interface IUseRequestReturn<T> {
  loading: Ref<boolean>
  error: Ref<boolean | Error>
  data: Ref<T | undefined>
  run: () => Promise<T | undefined>
}

/**
 * useRequest is a custom hook that handles async requests and responses.
 * @param func An async function that makes the request and returns a Promise with the response data.
 * @param options An object with the request options {immediate, initialData}.
 * @param options.immediate Whether to run the request immediately. Default: false.
 * @param options.initialData Initial data. Default: undefined.
 * @returns an object {loading, error, data, run}: the loading state, the error, the response data, and a function that starts the request.
 */
export default function useRequest<T>(
  func: () => Promise<IResData<T>>,
  options: IUseRequestOptions<T> = { immediate: false },
): IUseRequestReturn<T> {
  const loading = ref(false)
  const error = ref(false)
  const data = ref<T | undefined>(options.initialData) as Ref<T | undefined>
  const run = async () => {
    loading.value = true
    return func()
      .then((res) => {
        data.value = res.data
        error.value = false
        return data.value
      })
      .catch((err) => {
        error.value = err
        throw err
      })
      .finally(() => {
        loading.value = false
      })
  }

  options.immediate && run()
  return { loading, error, data, run }
}
