declare module 'pg' {
  export interface PoolConfig {
    connectionString?: string
  }

  export class Pool {
    constructor(config?: PoolConfig)
    connect(): Promise<{ release: () => void }>
    query<T = any>(text: string, params?: any[]): Promise<{ rows: T[] }>
    end(): Promise<void>
  }
}
