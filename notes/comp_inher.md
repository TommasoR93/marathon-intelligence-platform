What is the class? → its identity/abstraction
What does the class have or use to do its job? → its construction/dependencies

Inheritance models an “is-a” relationship. Composition models a “has-a” / “uses-a” relationship.

1. Inheritance: specialize a class

Animal
 ├── Dog
 └── Cat

class Animal {
    void eat() {
        System.out.println("Eating");
    }
}

class Dog extends Animal {
    void bark() {
        System.out.println("Woof");
    }
}

Architectural relationship is:
Dog IS-A Animal

When inheritance is a good choice

Use inheritance when:

The relationship is genuinely is-a.
The subtype should be usable wherever the parent is expected.
The parent defines a meaningful abstraction/contract.
The subclass is a stable specialization of that abstraction.
You actually benefit from polymorphism.

2. Composition: construct a class from other objects

Car
 ├── Engine
 └── Transmission

A Car is not an Engine.

Instead:
Car HAS-A Engine
Car HAS-A Transmission

So we use composition:
class Engine {
    void start() {
        System.out.println("Engine started");
    }
}

class Car {
    private final Engine engine;

    Car(Engine engine) {
        this.engine = engine;
    }

    void start() {
        engine.start();
    }
}

The architecture is:
        ┌──────────┐
        │   Car    │
        └────┬─────┘
             │ has
             ▼
        ┌──────────┐
        │  Engine  │
        └──────────┘
Notice something important about construction:
Car(Engine engine)

The Car receives its Engine from outside.
That means the Car doesn't need to know exactly how the engine is created.
This is one of the biggest advantages of composition.

Think about a class in two dimensions:

                 CLASS ARCHITECTURE
                        │
          ┌─────────────┴─────────────┐
          │                           │
       Identity                    Behavior
          │                           │
    "What am I?"                "What do I use?"
          │                           │
    inheritance                  composition
      "is-a"                     "has-a"

For example":
Dog
 │
 └── IS-A → Animal
But:
Dog
 │
 ├── HAS-A → Heart
 └── USES-A → FoodRepository

So a class can inherit from one abstraction while being composed from many collaborators.

- Composition is often more flexible
- Construction is where composition is very powerful (keep in mind dependency injection which is a consequence of composition)
- Inheritance affects the class hierarchy; composition affects the object graph

Question 1: "Is this thing a specialized version of another thing?"
If yes, consider inheritance.

SavingsAccount IS-A Account
Dog IS-A Animal
AdminUser IS-A User

Question 2: "Does this thing need another object to perform its responsibilities?"
If yes, consider composition.

Car HAS-A Engine
OrderService USES-A PaymentGateway
Controller USES-A Repository
Computer HAS-A CPU

9. Composition vs inheritance from the construction perspective
This is where the difference becomes very concrete.

Inheritance
The relationship is determined by the class definition:

class Dog extends Animal
You don't construct a Dog by passing it an Animal:
new Dog(animal) // not what inheritance means
The relationship is built into the type:
Dog
 └── inherits Animal

Composition
The relationship can be determined during object construction:

new Car(engine)
You can therefore change the composition:
new Car(gasEngine)
new Car(electricEngine)

without creating different subclasses:
Car
 ├── GasEngine
 └── ElectricEngine

This is a huge architectural advantage.

10. A practical example

Imagine you're building a payment system.
You might have:

Payment
 ├── CardPayment
 ├── PayPalPayment
 └── BankTransferPayment

Inheritance can make sense if these really represent different kinds of payment:

But each payment might need a payment processor:
CardPayment
     │
     └── uses → CardProcessor

PayPalPayment
     │
     └── uses → PayPalProcessor

So your architecture could combine both:
                 Payment
                    ▲
          ┌─────────┼─────────┐
          │         │         │
     CardPayment PayPal    BankPayment
          │
          ▼
    CardProcessor

Composition and inheritance aren't competing techniques. Good architectures often use both.
Inheritance defines the family of types.
Composition defines the collaborators that make each type work.

In one sentence:
Inheritance answers "what kind of thing is this?" Composition answers "what does this thing need/use to do its job?"






