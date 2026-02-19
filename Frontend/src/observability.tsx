import React from 'react'
import { init, getLogger } from 'loglevel'
import * as Sentry from '@sentry/react'

// Initialize Sentry for error tracking (optional)
Sentry.init({
  dsn: process.env.VITE_SENTRY_DSN || '',
  tracesSampleRate: 0.1,
})

// Simple client-side logger
init({
  level: process.env.NODE_ENV === 'production' ? 'warn' : 'debug'
})

export const logger = getLogger('frontend')

export function captureException(e: any) {
  Sentry.captureException(e)
}
