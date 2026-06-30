import React, { FormEvent, KeyboardEvent, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileText, MessageSquareText, Send } from 'lucide-react';
import toast from 'react-hot-toast';

import TopBar from '../components/layout/TopBar';
import Button from '../components/ui/Button';
import { ChatSource, queryDocuments } from '../services/chat';

interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  sources?: ChatSource[];
}

const suggestions = [
  '3号提单的发货人是谁？',
  '这份报关单的 HS 编码是什么？',
  '商业发票的总金额是多少？',
];

const DocumentChat: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);

  const sendQuestion = async (value: string) => {
    const trimmed = value.trim();
    if (!trimmed || loading) return;

    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: trimmed,
    };
    setMessages((current) => [...current, userMessage]);
    setQuestion('');
    setLoading(true);

    try {
      const response = await queryDocuments(trimmed);
      setMessages((current) => [
        ...current,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content: response.answer,
          sources: response.sources,
        },
      ]);
    } catch (error) {
      toast.error((error as Error).message || '查询失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    sendQuestion(question);
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendQuestion(question);
    }
  };

  return (
    <>
      <TopBar
        title="单据智能问答"
        subtitle="根据已提取和审核的物流单据进行对话式查询"
      />

      <section className="flex h-[calc(100vh-10rem)] min-h-[560px] flex-col overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
        <div className="flex-1 overflow-y-auto px-6 py-5">
          {messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                <MessageSquareText className="h-6 w-6" />
              </div>
              <h2 className="text-lg font-semibold text-slate-900">查询物流单据</h2>
              <p className="mt-1 max-w-md text-sm text-slate-500">
                回答仅依据已提取的数据，并提供对应的来源单据。
              </p>
              <div className="mt-6 flex max-w-2xl flex-wrap justify-center gap-2">
                {suggestions.map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    onClick={() => sendQuestion(suggestion)}
                    className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 hover:border-brand-300 hover:bg-brand-50"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-5">
              {messages.map((message) => (
                <div
                  key={message.id}
                  className={message.role === 'user' ? 'flex justify-end' : 'flex justify-start'}
                >
                  <div
                    className={
                      message.role === 'user'
                        ? 'max-w-[80%] rounded-lg bg-brand-600 px-4 py-3 text-sm text-white'
                        : 'max-w-[86%] border-l-2 border-brand-400 pl-4 text-sm leading-6 text-slate-800'
                    }
                  >
                    <p className="whitespace-pre-wrap">{message.content}</p>
                    {message.sources && message.sources.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        {message.sources.map((source) => (
                          <Link
                            key={source.document_id}
                            to={`/review/${source.document_id}`}
                            className="inline-flex items-center gap-1.5 rounded border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-600 hover:border-brand-300 hover:text-brand-700"
                          >
                            <FileText className="h-3.5 w-3.5" />
                            {source.filename}
                          </Link>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {loading && (
                <div className="border-l-2 border-brand-300 pl-4 text-sm text-slate-500">
                  正在检索已审核的单据数据...
                </div>
              )}
            </div>
          )}
        </div>

        <form onSubmit={handleSubmit} className="border-t border-slate-200 bg-slate-50 p-4">
          <div className="mx-auto flex max-w-3xl items-end gap-3">
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={handleKeyDown}
              rows={2}
              maxLength={500}
              placeholder="请输入关于提单、发票、发货人、金额或 HS 编码的问题..."
              className="min-h-[64px] flex-1 resize-none rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
            <Button
              type="submit"
              loading={loading}
              disabled={!question.trim()}
              icon={<Send className="h-4 w-4" />}
              className="h-10"
            >
              发送
            </Button>
          </div>
        </form>
      </section>
    </>
  );
};

export default DocumentChat;
