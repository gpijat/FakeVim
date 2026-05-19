#include "fakevimproxy.h"

#include <QObject>
#include <QString>
#include <QTextEdit>

FakeVimProxy::FakeVimProxy(QObject *handler, QObject *parent)
    : QObject(parent)
{
    FakeVimHandler *h = qobject_cast<FakeVimHandler*>(handler);

    h->commandBufferChanged.set([this, h](const QString &msg, int cursorPos, int anchorPos, int messageLevel) {
        call_commandBufferChanged(msg, cursorPos, anchorPos, messageLevel, h);
    });
    h->statusDataChanged.set([this](const QString &msg) {
        call_statusDataChanged(msg);
    });
    h->extraInformationChanged.set([this](const QString &msg) {
        call_extraInformationChanged(msg);
    });
    h->selectionChanged.set([this](const QList<QTextEdit::ExtraSelection> &selection) {
        call_selectionChanged(selection);
    });
    h->highlightMatches.set([this](const QString &needle) {
        call_highlightMatches(needle);
    });
    h->moveToMatchingParenthesis.set([this](bool *moved, bool *forward, QTextCursor *cursor) {
        call_moveToMatchingParenthesis(moved, forward, cursor);
    });
    h->checkForElectricCharacter.set([this](bool *result, QChar c) {
        call_checkForElectricCharacter(result, c);
    });
    h->indentRegion.set([this](int beginLine, int endLine, QChar typedChar) {
        call_indentRegion(beginLine, endLine, typedChar);
    });
    h->simpleCompletionRequested.set([this](const QString &needle, bool forward) {
        call_simpleCompletionRequested(needle, forward);
    });
    h->windowCommandRequested.set([this](const QString &key, int count) {
        call_windowCommandRequested(key, count);
    });
    h->findRequested.set([this](bool reverse) {
        call_findRequested(reverse);
    });
    h->findNextRequested.set([this](bool reverse) {
        call_findNextRequested(reverse);
    });
    h->handleExCommandRequested.set([this](bool *handled, const ExCommand &cmd) {
        call_handleExCommandRequested(handled, cmd);
    });
    h->requestDisableBlockSelection.set([this]() {
        call_requestDisableBlockSelection();
    });
    h->requestSetBlockSelection.set([this](const QTextCursor &cursor) {
        call_requestSetBlockSelection(cursor);
    });
    h->requestBlockSelection.set([this](QTextCursor *cursor) {
        call_requestBlockSelection(cursor);
    });
    h->requestHasBlockSelection.set([this](bool *on) {
        call_requestHasBlockSelection(on);
    });
    h->foldToggle.set([this](int depth) {
        call_foldToggle(depth);
    });
    h->foldAll.set([this](bool fold) {
        call_foldAll(fold);
    });
    h->fold.set([this](int depth, bool dofold) {
        call_fold(depth, dofold);
    });
    h->foldGoTo.set([this](int count, bool current) {
        call_foldGoTo(count, current);
    });
    h->requestJumpToLocalMark.set([this](QChar mark, bool backTickMode, const QString &fileName) {
        call_jumpToLocalMark(mark, backTickMode, fileName);
    });
    h->requestJumpToGlobalMark.set([this](QChar mark, bool backTickMode, const QString &fileName) {
        call_jumpToGlobalMark(mark, backTickMode, fileName);
    });
    h->completionRequested.set([this]() {
        call_completionRequested();
    });
    h->tabPreviousRequested.set([this]() {
        call_tabPrevious();
    });
    h->tabNextRequested.set([this]() {
        call_tabNext();
    });
}

void FakeVimProxy::call_commandBufferChanged(const QString &msg, int cursorPos,
        int anchorPos, int messageLevel, FakeVimHandler *eventFilter)
{
    commandBufferChanged(msg, cursorPos, anchorPos, messageLevel, eventFilter);
}

void FakeVimProxy::call_statusDataChanged(const QString &msg)
{
    statusDataChanged(msg);
}

void FakeVimProxy::call_extraInformationChanged(const QString &msg)
{
    extraInformationChanged(msg);
}

void FakeVimProxy::call_selectionChanged(const QList<QTextEdit::ExtraSelection> &selection)
{
    selectionChanged(selection);
}

void FakeVimProxy::call_highlightMatches(const QString &needle)
{
    highlightMatches(needle);
}

void FakeVimProxy::call_moveToMatchingParenthesis(bool *moved, bool *forward, QTextCursor *cursor)
{
    const QTextCursor cursor2 = moveToMatchingParenthesis();
    // A null cursor means no matching parenthesis was found (no movement).
    // A valid cursor means movement occurred.
    *moved = !cursor2.isNull();
    if (*moved) {
        *forward = cursor2.position() > cursor->position();
        *cursor = cursor2;
    }
}

void FakeVimProxy::call_checkForElectricCharacter(bool *result, QChar c)
{
    *result = checkForElectricCharacter(c);
}

void FakeVimProxy::call_indentRegion(int beginLine, int endLine, QChar typedChar)
{
    indentRegion(beginLine, endLine, typedChar);
}

void FakeVimProxy::call_completionRequested()
{
    completionRequested();
}

void FakeVimProxy::call_simpleCompletionRequested(const QString &needle, bool forward)
{
    simpleCompletionRequested(needle, forward);
}

void FakeVimProxy::call_windowCommandRequested(const QString &key, int count)
{
    windowCommandRequested(key, count);
}

void FakeVimProxy::call_findRequested(bool reverse)
{
    findRequested(reverse);
}

void FakeVimProxy::call_findNextRequested(bool reverse)
{
    findNextRequested(reverse);
}

void FakeVimProxy::call_handleExCommandRequested(bool *handled, const FakeVim::Internal::ExCommand &cmd)
{
    *handled = handleExCommand(cmd);
}

void FakeVimProxy::call_requestDisableBlockSelection()
{
    disableBlockSelection();
}

void FakeVimProxy::call_requestSetBlockSelection(const QTextCursor &cursor)
{
    enableBlockSelection(cursor);
}

void FakeVimProxy::call_requestBlockSelection(QTextCursor *cursor)
{
    *cursor = blockSelection();
}

void FakeVimProxy::call_requestHasBlockSelection(bool *on)
{
    *on = hasBlockSelection();
}

void FakeVimProxy::call_foldToggle(int depth)
{
    foldToggle(depth);
}

void FakeVimProxy::call_foldAll(bool fold)
{
    foldAll(fold);
}

void FakeVimProxy::call_fold(int depth, bool fold)
{
    this->fold(depth, fold);
}

void FakeVimProxy::call_foldGoTo(int count, bool current)
{
    foldGoTo(count, current);
}

void FakeVimProxy::call_jumpToGlobalMark(QChar mark, bool backTickMode, const QString &fileName)
{
    jumpToGlobalMark(mark, backTickMode, fileName);
}

void FakeVimProxy::call_jumpToLocalMark(QChar mark, bool backTickMode, const QString &fileName)
{
    jumpToLocalMark(mark, backTickMode, fileName);
}

void FakeVimProxy::call_tabPrevious()
{
    tabPrevious();
}

void FakeVimProxy::call_tabNext()
{
    tabNext();
}
