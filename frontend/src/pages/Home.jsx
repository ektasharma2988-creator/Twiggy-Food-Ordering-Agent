import { useState } from 'react'
import Doodle from '../components/Doodle'

// `category` must match the cuisine filter on the restaurants page.
const cravings = [
  { category: 'Biryani', doodle: 'biryani', line: 'A handi of biryani is calling.' },
  { category: 'South Indian', doodle: 'dosa', line: 'Crisp dosa, extra chutney.' },
  { category: 'North Indian', doodle: 'samosa', line: 'Something hearty from the north.' },
  { category: 'Chinese', doodle: 'noodles', line: 'Slurpy noodles kind of day.' },
  { category: 'Pizza', doodle: 'pizza', line: 'Cheesy slices all round.' },
  { category: 'Healthy', doodle: 'salad', line: 'Keep it light and green.' },
  { category: 'Desserts', doodle: 'jalebi', line: 'Skip ahead to something sweet.' },
]

const steps = [
  { doodle: 'chilli', title: 'Pick a craving', text: 'Browse by city, cuisine, diet and price, or just ask Genie AI.' },
  { doodle: 'chai', title: 'Fill your cart', text: 'Add dishes from a restaurant menu and choose your address.' },
  { doodle: 'scooter', title: 'Check, then order', text: 'Preview the full bill before you place the order.' },
]

function Home({ user, onExplore, onSignup, onLogin }) {
  const [pick, setPick] = useState(null)

  function surpriseMe() {
    const others = cravings.filter((item) => item !== pick)
    setPick(others[Math.floor(Math.random() * others.length)])
  }

  function choose(category) {
    if (user) onExplore(category)
    else onSignup()
  }

  return (
    <div className="py-10 md:py-16">
      <section className="relative text-center">
        <Doodle name="chai" className="float absolute left-0 top-2 hidden w-28 -rotate-12 md:block lg:left-10" />
        <Doodle name="pizza" accent="#ff8a70" className="float absolute right-0 top-0 hidden w-28 rotate-12 md:block lg:right-10" />
        <Doodle name="icecream" accent="#9fdcbc" className="float absolute bottom-0 left-24 hidden w-20 rotate-6 lg:block" />
        <Doodle name="chilli" accent="#ff6b52" className="float absolute bottom-2 right-24 hidden w-20 -rotate-6 lg:block" />

        <h1 className="mx-auto max-w-2xl text-5xl font-extrabold leading-[1.05] md:text-7xl">
          Hungry? Let’s sort that out.
        </h1>
        <p className="mx-auto mt-5 max-w-xl text-lg text-stone-700">
          Find restaurants near you, build your plate, and let Genie AI help when you can’t decide.
        </p>

        <div className="mt-8 flex flex-wrap justify-center gap-4">
          {user ? (
            <button onClick={() => onExplore('All')} className="pop rounded-full bg-orange-600 px-8 py-4 font-extrabold text-white">
              Explore restaurants
            </button>
          ) : (
            <>
              <button onClick={onSignup} className="pop rounded-full bg-orange-600 px-8 py-4 font-extrabold text-white">
                Sign up
              </button>
              <button onClick={onLogin} className="pop rounded-full bg-white px-8 py-4 font-extrabold">
                Log in
              </button>
            </>
          )}
        </div>
      </section>

      <section className="card mt-16 rounded-[2rem] bg-white p-6 md:p-10">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h2 className="text-3xl font-extrabold">What are you craving?</h2>
          <button onClick={surpriseMe} className="pop rounded-full bg-[#ffb100] px-6 py-3 font-extrabold">
            Surprise me
          </button>
        </div>
        <p aria-live="polite" className="mt-3 min-h-6 font-bold text-orange-700">
          {pick ? `${pick.line} Tap ${pick.category} to go.` : ''}
        </p>

        <div className="mt-4 flex flex-wrap justify-center gap-4">
          {cravings.map((item) => (
            <button
              key={item.category}
              onClick={() => choose(item.category)}
              className={`craving w-32 rounded-3xl border-2 p-3 ${
                pick === item ? 'picked border-[#2b1b3d] bg-[#fff0b8]' : 'border-transparent'
              }`}
            >
              <Doodle name={item.doodle} className="mx-auto w-20" />
              <span className="mt-2 block text-sm font-extrabold">{item.category}</span>
            </button>
          ))}
        </div>
        {!user && <p className="mt-5 text-center text-sm text-stone-600">Sign up or log in to see restaurants and order.</p>}
      </section>

      <section className="mt-16">
        <h2 className="text-center text-3xl font-extrabold">From craving to doorstep</h2>
        <ol className="mt-8 grid gap-8 md:grid-cols-3">
          {steps.map((step, index) => (
            <li key={step.title} className="text-center">
              <Doodle name={step.doodle} accent={['#ff6b52', '#ffb100', '#9fdcbc'][index]} className="mx-auto w-28" />
              <h3 className="mt-3 text-xl font-extrabold">{index + 1}. {step.title}</h3>
              <p className="mx-auto mt-2 max-w-xs text-stone-700">{step.text}</p>
            </li>
          ))}
        </ol>
      </section>
    </div>
  )
}

export default Home
