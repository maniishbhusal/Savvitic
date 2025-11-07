import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { X } from 'lucide-react';
import type { SavedPost } from '@/lib/api';

interface SearchResultsProps {
  /** Search query */
  query: string;
  /** Total result count */
  count: number;
  /** Results array */
  results: SavedPost[];
  /** Clear search handler */
  onClear: () => void;
}

/**
 * SearchResults Component
 *
 * Shows search metadata and result count
 * - Display search query
 * - Show result count
 * - Clear search button
 *
 * @example
 * ```tsx
 * <SearchResults
 *   query="react"
 *   count={42}
 *   results={posts}
 *   onClear={() => setSearchQuery('')}
 * />
 * ```
 */
export const SearchResults = ({
  query,
  count,
  results,
  onClear,
}: SearchResultsProps) => {
  if (!query) return null;

  return (
    <div className="flex items-center justify-between mb-6">
      <div className="flex items-center gap-3">
        <h2 className="text-2xl font-bold">Search Results</h2>
        <Badge variant="secondary" className="text-sm">
          {count} {count === 1 ? 'result' : 'results'}
        </Badge>
      </div>
      <Button
        variant="ghost"
        size="sm"
        onClick={onClear}
        className="gap-2"
      >
        <X className="h-4 w-4" />
        Clear search
      </Button>
    </div>
  );
};

/**
 * HighlightedText Component
 *
 * Highlights matching text in search results
 *
 * @example
 * ```tsx
 * <HighlightedText
 *   text="This is a React component"
 *   highlight="react"
 * />
 * ```
 */
interface HighlightedTextProps {
  /** Text to display */
  text: string;
  /** Text to highlight */
  highlight: string;
  /** Custom class name */
  className?: string;
}

export const HighlightedText = ({
  text,
  highlight,
  className,
}: HighlightedTextProps) => {
  if (!highlight.trim()) {
    return <span className={className}>{text}</span>;
  }

  // Escape special regex characters
  const escapeRegex = (str: string) =>
    str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

  try {
    const regex = new RegExp(`(${escapeRegex(highlight)})`, 'gi');
    const parts = text.split(regex);

    return (
      <span className={className}>
        {parts.map((part, index) =>
          regex.test(part) ? (
            <mark
              key={index}
              className="bg-yellow-200 dark:bg-yellow-900 text-foreground font-medium"
            >
              {part}
            </mark>
          ) : (
            <span key={index}>{part}</span>
          )
        )}
      </span>
    );
  } catch (error) {
    // If regex fails, just return plain text
    return <span className={className}>{text}</span>;
  }
};
