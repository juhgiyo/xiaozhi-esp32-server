// Generic response format
export interface IResponse<T = any> {
  code: number | string
  data: T
  msg: string
  status: string | number
}

// Parameters of a paged request
export interface PageParams {
  page: number
  pageSize: number
  [key: string]: any
}

// Data of a paged response
export interface PageResult<T> {
  list: T[]
  total: number
  page: number
  pageSize: number
}
