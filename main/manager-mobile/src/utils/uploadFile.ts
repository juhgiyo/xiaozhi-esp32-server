import { getEnvBaseUrl } from './index'
import { toast } from './toast'

/**
 * Example of the file upload hook
 * @example
 * const { loading, error, data, progress, run } = useUpload<IUploadResult>(
 *   uploadUrl,
 *   {},
 *   {
 *     maxSize: 5, // at most 5MB
 *     sourceType: ['album'], // only from the album
 *     onProgress: (p) => console.log(`Upload progress: ${p}%`),
 *     onSuccess: (res) => console.log('Uploaded', res),
 *     onError: (err) => console.error('Upload failed', err),
 *   },
 * )
 */

/**
 * URLs for uploading files
 */
export const uploadFileUrl = {
  /** Upload address of the user avatar (reads the current BaseURL each time) */
  get USER_AVATAR() {
    return `${getEnvBaseUrl()}/user/avatar`
  },
}

/**
 * Generic file upload function (accepts a file path)
 * @param url Upload address
 * @param filePath Local file path
 * @param formData Extra form data
 * @param options Upload options
 */
export function useFileUpload<T = string>(url: string, filePath: string, formData: Record<string, any> = {}, options: Omit<UploadOptions, 'sourceType' | 'sizeType' | 'count'> = {}) {
  return useUpload<T>(
    url,
    formData,
    {
      ...options,
      sourceType: ['album'],
      sizeType: ['original'],
    },
    filePath,
  )
}

export interface UploadOptions {
  /** Maximum number of images. Default: 1 */
  count?: number
  /** Size of the images: original or compressed */
  sizeType?: Array<'original' | 'compressed'>
  /** Source of the images: album or camera */
  sourceType?: Array<'album' | 'camera'>
  /** Maximum file size in MB */
  maxSize?: number //
  /** Called with the upload progress */
  onProgress?: (progress: number) => void
  /** Called when the upload succeeds */
  onSuccess?: (res: Record<string, any>) => void
  /** Called when the upload fails */
  onError?: (err: Error | UniApp.GeneralCallbackResult) => void
  /** Called when the upload ends (whether it succeeded or failed) */
  onComplete?: () => void
}

/**
 * File upload hook
 * @template T Type of the data returned after the upload
 * @param url Upload address
 * @param formData Extra form data
 * @param options Upload options
 * @returns The upload state and controls
 */
export function useUpload<T = string>(url: string, formData: Record<string, any> = {}, options: UploadOptions = {},
  /** File path, skips the file picker */
  directFilePath?: string) {
  /** Uploading state */
  const loading = ref(false)
  /** Upload error state */
  const error = ref(false)
  /** Response data after the upload */
  const data = ref<T>()
  /** Upload progress (0-100) */
  const progress = ref(0)

  /** Read the upload options and set the defaults */
  const {
    /** Maximum number of images */
    count = 1,
    /** Size of the images */
    sizeType = ['original', 'compressed'],
    /** Source of the images */
    sourceType = ['album', 'camera'],
    /** Maximum file size (MB) */
    maxSize = 10,
    /** Progress callback */
    onProgress,
    /** Success callback */
    onSuccess,
    /** Error callback */
    onError,
    /** Complete callback */
    onComplete,
  } = options

  /**
   * Check whether the file is too large
   * @param size File size in bytes
   * @returns Whether the check passed
   */
  const checkFileSize = (size: number) => {
    const sizeInMB = size / 1024 / 1024
    if (sizeInMB > maxSize) {
      toast.warning(`The file cannot be larger than ${maxSize}MB`)
      return false
    }
    return true
  }
  /**
   * Choose a file and upload it
   * Uses a different picker for each platform:
   * - WeChat mini programs use chooseMedia
   * - Other platforms use chooseImage
   */
  const run = () => {
    if (directFilePath) {
      // Use the given file path directly
      loading.value = true
      progress.value = 0
      uploadFile<T>({
        url,
        tempFilePath: directFilePath,
        formData,
        data,
        error,
        loading,
        progress,
        onProgress,
        onSuccess,
        onError,
        onComplete,
      })
      return
    }

    // #ifdef MP-WEIXIN
    // Use the chooseMedia API in WeChat mini programs
    uni.chooseMedia({
      count,
      mediaType: ['image'], // Only images are supported
      sourceType,
      success: (res) => {
        const file = res.tempFiles[0]
        // Check the file size
        if (!checkFileSize(file.size))
          return

        // Start the upload
        loading.value = true
        progress.value = 0
        uploadFile<T>({
          url,
          tempFilePath: file.tempFilePath,
          formData,
          data,
          error,
          loading,
          progress,
          onProgress,
          onSuccess,
          onError,
          onComplete,
        })
      },
      fail: (err) => {
        console.error('Failed to choose a media file:', err)
        error.value = true
        onError?.(err)
      },
    })
    // #endif

    // #ifndef MP-WEIXIN
    // Use the chooseImage API outside of WeChat mini programs
    uni.chooseImage({
      count,
      sizeType,
      sourceType,
      success: (res) => {
        console.log('Image selected:', res)

        // Start the upload
        loading.value = true
        progress.value = 0
        uploadFile<T>({
          url,
          tempFilePath: res.tempFilePaths[0],
          formData,
          data,
          error,
          loading,
          progress,
          onProgress,
          onSuccess,
          onError,
          onComplete,
        })
      },
      fail: (err) => {
        console.error('Failed to choose an image:', err)
        error.value = true
        onError?.(err)
      },
    })
    // #endif
  }

  return { loading, error, data, progress, run }
}

/**
 * Options of a file upload
 * @template T Type of the data returned after the upload
 */
interface UploadFileOptions<T> {
  /** Upload address */
  url: string
  /** Temporary file path */
  tempFilePath: string
  /** Extra form data */
  formData: Record<string, any>
  /** Response data after the upload */
  data: Ref<T | undefined>
  /** Upload error state */
  error: Ref<boolean>
  /** Uploading state */
  loading: Ref<boolean>
  /** Upload progress (0-100) */
  progress: Ref<number>
  /** Upload progress callback */
  onProgress?: (progress: number) => void
  /** Upload success callback */
  onSuccess?: (res: Record<string, any>) => void
  /** Upload error callback */
  onError?: (err: Error | UniApp.GeneralCallbackResult) => void
  /** Upload complete callback */
  onComplete?: () => void
}

/**
 * Run the file upload
 * @template T Type of the data returned after the upload
 * @param options Upload options
 */
function uploadFile<T>({
  url,
  tempFilePath,
  formData,
  data,
  error,
  loading,
  progress,
  onProgress,
  onSuccess,
  onError,
  onComplete,
}: UploadFileOptions<T>) {
  try {
    // Create the upload task
    const uploadTask = uni.uploadFile({
      url,
      filePath: tempFilePath,
      name: 'file', // Key of the file
      formData,
      header: {
        // In H5, do not set the Content-Type by hand. The browser handles the multipart format
        // #ifndef H5
        'Content-Type': 'multipart/form-data',
        // #endif
      },
      // Make sure the file name is valid
      success: (uploadFileRes) => {
        console.log('File uploaded:', uploadFileRes)
        try {
          // Parse the response data
          const { data: _data } = JSON.parse(uploadFileRes.data)
          // Uploaded
          data.value = _data as T
          onSuccess?.(_data)
        }
        catch (err) {
          // Failed to parse the response
          console.error('Failed to parse the upload response:', err)
          error.value = true
          onError?.(new Error('Failed to parse the upload response'))
        }
      },
      fail: (err) => {
        // The upload request failed
        console.error('Failed to upload the file:', err)
        error.value = true
        onError?.(err)
      },
      complete: () => {
        // Runs whether it succeeded or failed
        loading.value = false
        onComplete?.()
      },
    })

    // Listen for the upload progress
    uploadTask.onProgressUpdate((res) => {
      progress.value = res.progress
      onProgress?.(res.progress)
    })
  }
  catch (err) {
    // Failed to create the upload task
    console.error('Failed to create the upload task:', err)
    error.value = true
    loading.value = false
    onError?.(new Error('Failed to create the upload task'))
  }
}
