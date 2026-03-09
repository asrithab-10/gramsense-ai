/**
 * VoiceInput Component - Voice recording UI with transcription
 */

import React, { useState } from 'react';
import { useSpeechInput } from '../hooks/useSpeechInput';

interface VoiceInputProps {
  language?: string;
  onTranscription: (text: string) => void;
  placeholder?: string;
}

export const VoiceInput: React.FC<VoiceInputProps> = ({
  language = 'en',
  onTranscription,
  placeholder = 'Click microphone to speak',
}) => {
  const {
    isRecording,
    isProcessing,
    audioLevel,
    transcription,
    confidence,
    error,
    startRecording,
    stopRecording,
    cancelRecording,
    clearTranscription,
  } = useSpeechInput(language);

  const [showConfirmation, setShowConfirmation] = useState(false);

  // Handle start/stop recording
  const handleToggleRecording = async () => {
    if (isRecording) {
      await stopRecording();
      setShowConfirmation(true);
    } else {
      await startRecording();
    }
  };

  // Handle confirmation
  const handleConfirm = () => {
    onTranscription(transcription);
    setShowConfirmation(false);
    clearTranscription();
  };

  const handleCancel = () => {
    setShowConfirmation(false);
    clearTranscription();
  };

  return (
    <div className="voice-input">
      {/* Microphone Button */}
      <button
        onClick={handleToggleRecording}
        disabled={isProcessing}
        className={`p-3 rounded-full transition-all ${
          isRecording
            ? 'bg-red-500 hover:bg-red-600 animate-pulse'
            : 'bg-blue-500 hover:bg-blue-600'
        } text-white disabled:opacity-50 disabled:cursor-not-allowed`}
        aria-label={isRecording ? 'Stop recording' : 'Start recording'}
        title={isRecording ? 'Stop recording' : 'Start recording'}
      >
        {isProcessing ? (
          <svg className="w-6 h-6 animate-spin" fill="none" viewBox="0 0 24 24">
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            />
          </svg>
        ) : (
          <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
            <path
              fillRule="evenodd"
              d="M7 4a3 3 0 016 0v4a3 3 0 11-6 0V4zm4 10.93A7.001 7.001 0 0017 8a1 1 0 10-2 0A5 5 0 015 8a1 1 0 00-2 0 7.001 7.001 0 006 6.93V17H6a1 1 0 100 2h8a1 1 0 100-2h-3v-2.07z"
              clipRule="evenodd"
            />
          </svg>
        )}
      </button>

      {/* Recording Indicator */}
      {isRecording && (
        <div className="mt-2">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse" />
            <span className="text-sm text-gray-600">Recording...</span>
            <button
              onClick={cancelRecording}
              className="ml-auto text-sm text-red-600 hover:text-red-700"
              aria-label="Cancel recording"
            >
              Cancel
            </button>
          </div>

          {/* Audio Level Visualization */}
          <div className="mt-2 h-2 bg-gray-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-500 transition-all duration-100"
              style={{ width: `${audioLevel}%` }}
            />
          </div>
        </div>
      )}

      {/* Processing Indicator */}
      {isProcessing && (
        <div className="mt-2 text-sm text-gray-600">
          Processing audio...
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="mt-2 p-2 bg-red-50 border border-red-200 rounded text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Transcription Confirmation */}
      {showConfirmation && transcription && (
        <div className="mt-2 p-3 bg-gray-50 border border-gray-200 rounded">
          <div className="text-sm font-medium text-gray-700 mb-2">
            Transcription:
          </div>
          <div className="text-sm text-gray-900 mb-2">{transcription}</div>
          {confidence < 0.7 && (
            <div className="text-xs text-yellow-600 mb-2">
              Low confidence - please review
            </div>
          )}
          <div className="flex gap-2">
            <button
              onClick={handleConfirm}
              className="px-3 py-1 bg-blue-500 text-white rounded text-sm hover:bg-blue-600"
            >
              Use This
            </button>
            <button
              onClick={handleCancel}
              className="px-3 py-1 bg-gray-300 text-gray-700 rounded text-sm hover:bg-gray-400"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
