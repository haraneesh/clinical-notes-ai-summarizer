import { createClient, RedisClientType } from 'redis'

let client: RedisClientType | null = null

export async function getRedisClient(): Promise<RedisClientType> {
  if (!client) {
    const redisUrl = process.env.REDIS_URL
    if (!redisUrl) {
      throw new Error('REDIS_URL environment variable not set')
    }

    client = createClient({
      url: redisUrl,
    })

    client.on('error', (err) => {
      console.error('Redis Client Error', err)
    })

    await client.connect()
  }

  return client
}

export interface ProgressMessage {
  agent: string
  message: string
  timestamp?: string
}

export async function publishProgress(
  jobId: string,
  progress: ProgressMessage
): Promise<number> {
  const redisClient = await getRedisClient()
  const channel = `job:${jobId}:progress`
  const message = JSON.stringify({
    ...progress,
    timestamp: progress.timestamp || new Date().toISOString(),
  })

  return redisClient.publish(channel, message)
}

export async function subscribeProgress(
  jobId: string,
  callback: (message: ProgressMessage) => void
): Promise<() => Promise<void>> {
  const redisClient = await getRedisClient()
  const channel = `job:${jobId}:progress`

  const subscriber = redisClient.duplicate()
  await subscriber.connect()

  await subscriber.subscribe(channel, (message) => {
    try {
      const parsed = JSON.parse(message)
      callback(parsed)
    } catch (err) {
      console.error('Failed to parse progress message:', err)
    }
  })

  return async () => {
    await subscriber.quit()
  }
}

export async function closeRedis(): Promise<void> {
  if (client) {
    await client.quit()
    client = null
  }
}
