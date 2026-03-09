/**
 * Error handling utilities for AI services
 */

export class AIServiceError extends Error {
  constructor(
    message: string,
    public code: string,
    public fallbackAvailable: boolean = false,
    public retrySuggested: boolean = false
  ) {
    super(message);
    this.name = 'AIServiceError';
  }
}

export interface ErrorResponse {
  error: string;
  error_code?: string;
  details?: any;
  fallback_available?: boolean;
  retry_suggested?: boolean;
  retry_after?: number;
}

/**
 * Handle AI service errors with appropriate fallbacks
 */
export const handleAIError = (
  error: any,
  context: string,
  onFallback?: () => void,
  onRetry?: () => void
): void => {
  console.error(`AI Service Error in ${context}:`, error);

  let errorMessage = 'An error occurred';
  let fallbackAvailable = false;
  let retrySuggested = false;

  if (error.response?.data) {
    const data: ErrorResponse = error.response.data;
    errorMessage = data.error || errorMessage;
    fallbackAvailable = data.fallback_available || false;
    retrySuggested = data.retry_suggested || false;
  } else if (error.message) {
    errorMessage = error.message;
  }

  // Show notification (you can integrate with your notification system)
  if (fallbackAvailable && onFallback) {
    console.warn(`${errorMessage}. Fallback available.`);
    onFallback();
  } else if (retrySuggested && onRetry) {
    console.warn(`${errorMessage}. Retry suggested.`);
    onRetry();
  } else {
    console.error(errorMessage);
  }
};

/**
 * Retry function with exponential backoff
 */
export async function retryWithBackoff<T>(
  fn: () => Promise<T>,
  maxRetries: number = 2,
  baseDelay: number = 1000
): Promise<T> {
  let lastError: Error;

  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      return await fn();
    } catch (error) {
      lastError = error as Error;

      if (attempt < maxRetries) {
        const delay = baseDelay * Math.pow(2, attempt);
        console.log(`Retry attempt ${attempt + 1}/${maxRetries} after ${delay}ms`);
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    }
  }

  throw lastError!;
}
