export const currentUser = {
  id: 'u1',
  name: 'Garv Sharma',
  firstName: 'Garv',
  email: 'garv@example.com',
  avatar: 'https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=160&auto=format&fit=crop&q=80',
};

export const membersList = [
  {
    id: 'u1',
    name: 'Garv',
    fullName: 'Garv Sharma',
    email: 'garv@example.com',
    avatar: 'https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=160&auto=format&fit=crop&q=80',
  },
  {
    id: 'u2',
    name: 'Sister',
    fullName: 'Ananya Sharma',
    email: 'ananya@example.com',
    avatar: 'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=160&auto=format&fit=crop&q=80',
  },
  {
    id: 'u3',
    name: 'Friend',
    fullName: 'Rohan Verma',
    email: 'rohan@example.com',
    avatar: 'https://images.unsplash.com/photo-1599566150163-29194dcaad36?w=160&auto=format&fit=crop&q=80',
  },
  {
    id: 'u4',
    name: 'Kabir',
    fullName: 'Kabir Mehta',
    email: 'kabir@example.com',
    avatar: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=160&auto=format&fit=crop&q=80',
  },
];

export const groupsData = [
  {
    id: 'goa-trip',
    name: 'Goa Trip',
    membersCount: 3,
    expensesCount: 8,
    totalExpenses: 8900,
    balance: 500,
    coverImage:
      'https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&auto=format&fit=crop&q=80',
    members: [membersList[0], membersList[1], membersList[2]],
    activities: [
      {
        id: 'a1',
        title: 'Dinner at Beach Cafe',
        amount: 1500,
        paidBy: 'Garv',
        time: '2h ago',
        category: 'food',
      },
      {
        id: 'a2',
        title: 'Cab Booking',
        amount: 600,
        paidBy: 'Sister',
        time: '1d ago',
        category: 'transport',
      },
      {
        id: 'a3',
        title: 'Beach Shack & Drinks',
        amount: 2400,
        paidBy: 'Garv',
        time: '2d ago',
        category: 'food',
      },
      {
        id: 'a4',
        title: 'Scooter Rental',
        amount: 1200,
        paidBy: 'Friend',
        time: '3d ago',
        category: 'transport',
      },
    ],
  },
  {
    id: 'hostel-room',
    name: 'Hostel Room',
    membersCount: 4,
    expensesCount: 12,
    totalExpenses: 14200,
    balance: -250,
    coverImage:
      'https://images.unsplash.com/photo-1555854877-bab0e564b8d5?w=800&auto=format&fit=crop&q=80',
    members: membersList,
    activities: [
      {
        id: 'h1',
        title: 'Wi-Fi & Electricity Bill',
        amount: 2200,
        paidBy: 'Kabir',
        time: '5h ago',
        category: 'utilities',
      },
      {
        id: 'h2',
        title: 'Groceries & Snacks',
        amount: 950,
        paidBy: 'Garv',
        time: '2d ago',
        category: 'food',
      },
    ],
  },
  {
    id: 'friends-circle',
    name: 'Friends Circle',
    membersCount: 5,
    expensesCount: 15,
    totalExpenses: 19600,
    balance: 300,
    coverImage:
      'https://images.unsplash.com/photo-1529156069898-49953e39b3ac?w=800&auto=format&fit=crop&q=80',
    members: [membersList[0], membersList[2], membersList[3]],
    activities: [
      {
        id: 'f1',
        title: 'Movie Night Tickets',
        amount: 1800,
        paidBy: 'Garv',
        time: '1d ago',
        category: 'entertainment',
      },
    ],
  },
];

export const settlementsData = [
  {
    id: 's1',
    from: membersList[1], // Sister
    to: membersList[0],   // Garv
    amount: 300,
    status: 'pending',
  },
  {
    id: 's2',
    from: membersList[2], // Friend
    to: membersList[0],   // Garv
    amount: 200,
    status: 'pending',
  },
];
