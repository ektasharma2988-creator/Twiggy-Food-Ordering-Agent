
function Account({ user, onLogout }) {
  return (
    <div className="mx-auto max-w-3xl py-10">
      <section className="rounded-3xl bg-white p-8 shadow-sm md:p-10">
        <div className="text-center">
          <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full bg-orange-100 text-5xl">
            👤
          </div>

          <h1 className="mt-5 text-3xl font-black">
            My Account
          </h1>

          <p className="mt-2 text-stone-500">
            Manage your Twiggy account
          </p>
        </div>

        <div className="mt-10 space-y-5">
          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Name
            </p>
            <p className="mt-1 text-lg font-bold">
              {user?.name || 'Not available'}
            </p>
          </div>

          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Email
            </p>
            <p className="mt-1 break-all text-lg font-bold">
              {user?.email || 'Not available'}
            </p>
          </div>

          <div className="rounded-xl bg-orange-50 p-5">
            <p className="text-sm font-semibold text-stone-500">
              Account ID
            </p>
            <p className="mt-1 break-all text-lg font-bold">
              {user?.id || user?.user_id || 'Not available'}
            </p>
          </div>
        </div>

        <button
          onClick={onLogout}
          className="mt-8 w-full rounded-xl border border-red-200 px-6 py-4 font-bold text-red-600 hover:bg-red-50"
        >
          Logout
        </button>
      </section>
    </div>
  )
}

export default Account
