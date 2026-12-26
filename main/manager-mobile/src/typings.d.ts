// Put types that are used everywhere here

declare global {
  interface IResData<T> {
    code: number
    msg: string
    data: T
  }

  // Parameters of uni.uploadFile
  interface IUniUploadFileOptions {
    file?: File
    files?: UniApp.UploadFileOptionFiles[]
    filePath?: string
    name?: string
    formData?: any
  }

  interface IUserInfo {
    nickname?: string
    avatar?: string
    /** WeChat openid. This field does not exist outside of WeChat */
    openid?: string
    token?: string
  }
}

export {} // Prevents module pollution
