import * as React from 'react'
import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import { twMerge } from 'tailwind-merge'
import clsx, { type ClassValue } from 'clsx'

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

const buttonVariants = cva(
  'inline-flex items-center justify-center whitespace-nowrap rounded-[10px] text-sm font-medium transition-all duration-300 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50',
  {
    variants: {
      variant: {
        default:
          'bg-primary text-primary-foreground shadow-[0_0_0_0_var(--shadow-primary)] hover:shadow-[0_0_20px_0_var(--shadow-primary)] hover:brightness-110',
        destructive:
          'bg-destructive text-destructive-foreground hover:bg-destructive/90 hover:shadow-lg',
        outline:
          'border border-border bg-transparent hover:bg-[var(--shadow-warm1)] hover:border-primary/50 text-foreground',
        secondary:
          'bg-secondary text-secondary-foreground hover:bg-[var(--shadow-brand1)]',
        ghost:
          'hover:bg-[var(--shadow-brand1)] hover:text-primary',
        link: 'text-primary underline-offset-4 hover:underline',
        dominican: 'btn-dominican',
        brand:
          'bg-gradient-brand text-white border-0 shadow-caribbean hover:shadow-glow hover:scale-[1.02] transition-all duration-300',
        'brand-outline':
          'border-2 border-primary text-primary bg-transparent hover:bg-primary/10 transition-colors',
        'brand-ghost':
          'text-primary hover:bg-primary/10 hover:text-primary transition-colors',
        premium:
          'bg-gradient-brand text-white border-0 shadow-lg shadow-primary/25 hover:shadow-xl hover:shadow-primary/30 hover:scale-[1.02] transition-all duration-300 relative overflow-hidden',
        tonal:
          'bg-secondary text-primary hover:bg-[var(--shadow-warm1)]',
        elevated:
          'bg-card text-foreground border border-border shadow-md hover:shadow-lg hover:border-primary/30',
      },
      size: {
        default: 'h-11 px-4 py-2',
        sm: 'h-9 rounded-[10px] px-3 text-xs',
        lg: 'h-12 rounded-[10px] px-8',
        xl: 'h-14 rounded-[10px] px-10 text-base font-semibold',
        icon: 'h-11 w-11 rounded-full',
      },
    },
    defaultVariants: {
      variant: 'default',
      size: 'default',
    },
  }
)

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
  VariantProps<typeof buttonVariants> {
  asChild?: boolean
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : 'button'
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    )
  }
)
Button.displayName = 'Button'

export { Button, buttonVariants }
