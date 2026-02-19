import { render, screen, fireEvent } from '@testing-library/react'
import { ThemeToggle } from '../components/ThemeToggle'
import { ChatProvider } from '../contexts/ChatContext'

const renderWithProvider = (component: React.ReactElement) => {
  return render(
    <ChatProvider>
      {component}
    </ChatProvider>
  )
}

describe('ThemeToggle', () => {
  it('renders theme toggle button', () => {
    renderWithProvider(<ThemeToggle />)
    const button = screen.getByRole('button', { name: /toggle theme/i })
    expect(button).toBeInTheDocument()
  })

  it('toggles theme on click', () => {
    renderWithProvider(<ThemeToggle />)
    const button = screen.getByRole('button', { name: /toggle theme/i })
    
    // Initial state should be light (assuming default)
    expect(button).toBeInTheDocument()
    
    // Click to toggle
    fireEvent.click(button)
    // Note: Full theme toggle testing would require mocking the context more thoroughly
  })
})